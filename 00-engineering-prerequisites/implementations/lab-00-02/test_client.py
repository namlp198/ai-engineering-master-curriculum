"""Đặc tả nghiệm thu LAB-00-02. Sửa code của bạn, không sửa test."""

import asyncio

import httpx
import pytest
from wb_client import (
    PermanentError,
    ResilientClient,
    RetriesExhausted,
    ShuttingDown,
    StreamTruncated,
)
from wb_config import Settings


def make(handler, **overrides):
    delays: list[float] = []

    async def sleep(seconds):
        delays.append(seconds)

    settings = Settings(base_url="http://mock.test", **overrides)
    client = ResilientClient(settings, transport=httpx.MockTransport(handler), sleep=sleep)
    return client, delays


def sequence(*responses):
    """Trả lần lượt từng response hoặc ném từng exception."""
    calls: list[httpx.Request] = []

    def handler(request):
        calls.append(request)
        item = responses[min(len(calls), len(responses)) - 1]
        if isinstance(item, Exception):
            raise item
        return item

    return handler, calls


def run(coro):
    return asyncio.run(coro)


def test_retry_until_success_with_same_correlation_id():
    handler, calls = sequence(httpx.Response(500), httpx.ReadTimeout("slow"), httpx.Response(200))
    client, delays = make(handler)
    assert run(client.request("GET", "/x")).status_code == 200
    assert len(calls) == 3 and len(delays) == 2
    assert len({c.headers["X-Correlation-ID"] for c in calls}) == 1


@pytest.mark.parametrize("status", [400, 401, 403, 404, 422])
def test_permanent_errors_are_not_retried(status):
    handler, calls = sequence(httpx.Response(status))
    client, _ = make(handler)
    with pytest.raises(PermanentError):
        run(client.request("GET", "/x"))
    assert len(calls) == 1


def test_retry_after_is_honoured():
    handler, _ = sequence(httpx.Response(429, headers={"Retry-After": "7"}), httpx.Response(200))
    client, delays = make(handler)
    run(client.request("GET", "/x"))
    assert delays == [7.0]


def test_retry_after_above_limit_fails_fast():
    handler, calls = sequence(httpx.Response(429, headers={"Retry-After": "3600"}))
    client, delays = make(handler)
    with pytest.raises(RetriesExhausted):
        run(client.request("GET", "/x"))
    assert len(calls) == 1 and delays == []


def test_backoff_is_jittered_and_capped():
    handler, _ = sequence(httpx.Response(503))
    client, delays = make(handler, max_attempts=6, backoff_base=1.0, backoff_cap=4.0)
    with pytest.raises(RetriesExhausted) as info:
        run(client.request("GET", "/x"))
    assert info.value.attempts == 6
    for delay, ceiling in zip(delays, [1, 2, 4, 4, 4], strict=True):
        assert 0 <= delay <= ceiling


@pytest.mark.parametrize("failure", [httpx.Response(500), httpx.ReadTimeout("slow")])
def test_post_without_idempotency_key_is_not_replayed(failure):
    handler, calls = sequence(failure, httpx.Response(200))
    client, _ = make(handler)
    with pytest.raises((PermanentError, RetriesExhausted)):
        run(client.request("POST", "/x"))
    assert len(calls) == 1


def test_post_with_idempotency_key_is_retried():
    handler, calls = sequence(httpx.Response(500), httpx.Response(201))
    client, _ = make(handler)
    assert run(client.request("POST", "/x", idempotency_key="k1")).status_code == 201
    assert [c.headers["Idempotency-Key"] for c in calls] == ["k1", "k1"]


async def collect(client):
    return [chunk async for chunk in client.stream_sse("/s")]


def sse(*chunks):
    return httpx.Response(200, text="".join(f"data: {c}\n\n" for c in chunks))


def test_stream_complete():
    handler, _ = sequence(sse("a", "b", "[DONE]"))
    client, _ = make(handler)
    assert run(collect(client)) == ["a", "b"]


def test_truncated_stream_is_an_error_and_not_replayed():
    handler, calls = sequence(sse("a"))
    client, _ = make(handler)
    with pytest.raises(StreamTruncated):
        run(collect(client))
    assert len(calls) == 1


def test_stream_retries_before_first_chunk():
    handler, calls = sequence(httpx.Response(503), sse("a", "[DONE]"))
    client, _ = make(handler)
    assert run(collect(client)) == ["a"]
    assert len(calls) == 2
    assert len({c.headers["X-Correlation-ID"] for c in calls}) == 1


def test_shutdown_drains_in_flight_and_rejects_new():
    async def scenario():
        release = asyncio.Event()

        async def handler(request):
            await release.wait()
            return httpx.Response(200)

        client, _ = make(handler)
        jobs = [asyncio.create_task(client.request("GET", "/x")) for _ in range(10)]
        await asyncio.sleep(0)
        closing = asyncio.create_task(client.shutdown(grace_s=1))
        await asyncio.sleep(0)
        with pytest.raises(ShuttingDown):
            await client.request("GET", "/x")
        release.set()
        await closing
        return [j.result().status_code for j in jobs]

    assert run(scenario()) == [200] * 10


def test_shutdown_cancels_after_grace():
    async def scenario():
        async def handler(request):
            await asyncio.sleep(60)
            return httpx.Response(200)

        client, _ = make(handler)
        job = asyncio.create_task(client.request("GET", "/x"))
        await asyncio.sleep(0)
        await client.shutdown(grace_s=0.05)
        return job.cancelled()

    assert run(scenario())
