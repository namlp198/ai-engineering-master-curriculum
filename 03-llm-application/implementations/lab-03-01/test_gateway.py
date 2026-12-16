import asyncio
import json

import httpx
import pytest
from gateway import (
    AllProvidersFailed,
    AnthropicProvider,
    OpenAICompatProvider,
    Price,
    ProviderError,
    Reply,
    Router,
    Usage,
    cost_usd,
)

MESSAGES = [{"role": "user", "content": "hỏi"}]
SCHEMA = {"type": "object"}


def mock(status=200, payload=None, seen=None):
    def handler(request):
        if seen is not None:
            seen.append(request)
        return httpx.Response(status, json=payload or {})

    return httpx.MockTransport(handler)


class Fake:
    def __init__(self, name, delay=0.0, error=None):
        self.name, self.delay, self.error = name, delay, error
        self.calls = self.cancelled = 0

    async def complete(self, system, messages, schema, max_tokens):
        self.calls += 1
        try:
            await asyncio.sleep(self.delay)
        except asyncio.CancelledError:
            self.cancelled += 1
            raise
        if self.error:
            raise self.error
        return Reply("{}", self.name, "end_turn", Usage(1, 0, 1))


def call(provider_or_router):
    return asyncio.run(provider_or_router.complete("s", MESSAGES, SCHEMA, 100))


def test_anthropic_request_and_usage():
    seen = []
    payload = {
        "model": "claude-opus-5-5",
        "stop_reason": "end_turn",
        "content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": "{}"}],
        "usage": {
            "input_tokens": 10,
            "cache_creation_input_tokens": 5,
            "cache_read_input_tokens": 100,
            "output_tokens": 30,
            "output_tokens_details": {"thinking_tokens": 12},
        },
    }
    reply = call(AnthropicProvider(api_key="k", transport=mock(payload=payload, seen=seen)))
    assert reply.text == "{}"
    assert reply.usage == Usage(15, 100, 30, 12)
    body = json.loads(seen[0].content)
    assert str(seen[0].url) == "https://api.anthropic.com/v1/messages"
    assert body["output_config"]["format"] == {"type": "json_schema", "schema": SCHEMA}
    assert body["fallbacks"] == "default"
    assert seen[0].headers["anthropic-beta"] == "server-side-fallback-2026-07-01"
    assert "temperature" not in body


def test_openai_request_and_cached_tokens():
    seen = []
    payload = {
        "choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}],
        "usage": {
            "prompt_tokens": 50,
            "completion_tokens": 7,
            "prompt_tokens_details": {"cached_tokens": 20},
        },
    }
    reply = call(OpenAICompatProvider("m", transport=mock(payload=payload, seen=seen)))
    assert reply.usage == Usage(30, 20, 7, None)
    body = json.loads(seen[0].content)
    assert body["messages"][0] == {"role": "system", "content": "s"}
    assert body["response_format"]["json_schema"]["strict"] is True


@pytest.mark.parametrize(
    ("status", "retryable"), [(429, True), (500, True), (529, True), (400, False), (401, False)]
)
def test_http_errors(status, retryable):
    with pytest.raises(ProviderError) as info:
        call(OpenAICompatProvider("m", transport=mock(status=status)))
    assert info.value.retryable is retryable


def test_cost():
    assert cost_usd(Usage(1_000_000, 1_000_000, 100_000), Price(4, 0.2, 20)) == pytest.approx(6.2)
    assert cost_usd(Usage(), Price(1, 1, 1)) is None


def test_fallback_on_retryable_error():
    backup = Fake("b")
    router = Router(Fake("a", error=ProviderError("HTTP 500", True)), backup)
    assert call(router).provider == "b"


def test_no_fallback_on_client_error():
    backup = Fake("b")
    with pytest.raises(ProviderError):
        call(Router(Fake("a", error=ProviderError("HTTP 400", False)), backup))
    assert backup.calls == 0


def test_hanging_primary_is_cancelled_and_falls_back():
    primary = Fake("a", delay=30)
    router = Router(primary, Fake("b"), primary_timeout=0.05, total_timeout=1)
    assert call(router).provider == "b"
    assert primary.cancelled == 1


def test_twenty_concurrent_requests_meet_deadline_without_leaks():
    primary, backup = Fake("a", delay=30), Fake("b", delay=30)
    router = Router(primary, backup, primary_timeout=0.05, total_timeout=0.15)

    async def scenario():
        loop = asyncio.get_running_loop()
        start = loop.time()
        results = await asyncio.gather(
            *(router.complete("s", MESSAGES, SCHEMA) for _ in range(20)), return_exceptions=True
        )
        leftover = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
        return results, leftover, loop.time() - start

    results, leftover, elapsed = asyncio.run(scenario())
    assert all(isinstance(r, AllProvidersFailed) for r in results)
    assert not leftover
    assert elapsed < 0.15 + 1.5
    assert (primary.cancelled, backup.cancelled) == (20, 20)


def test_caller_cancellation_reaches_provider():
    primary, backup = Fake("a", delay=30), Fake("b")

    async def scenario():
        task = asyncio.create_task(Router(primary, backup).complete("s", MESSAGES, SCHEMA))
        await asyncio.sleep(0.02)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(scenario())
    assert primary.cancelled == 1
    assert backup.calls == 0
