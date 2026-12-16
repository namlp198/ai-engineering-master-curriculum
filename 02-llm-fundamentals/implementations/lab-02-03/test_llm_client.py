import json

import httpx
import pytest
from llm_client import (
    AnthropicClient,
    Completion,
    LLMError,
    OpenAICompatClient,
    Price,
    StreamTruncated,
    cost_usd,
)

USER = [{"role": "user", "content": "hỏi"}]


def sse(*payloads):
    lines = [p if isinstance(p, str) else json.dumps(p) for p in payloads]
    return "".join(f"data: {line}\n\n" for line in lines).encode()


def transport(body, status=200, seen=None):
    def handler(request):
        if seen is not None:
            seen.append(request)
        return httpx.Response(status, content=body)

    return httpx.MockTransport(handler)


def ticking_clock():
    t = iter(range(100))
    return lambda: float(next(t))


OPENAI_OK = sse(
    {"choices": [{"delta": {"role": "assistant", "content": ""}}]},
    {"choices": [{"delta": {"content": "Xin "}}]},
    {"choices": [{"delta": {"content": "chào"}, "finish_reason": "stop"}]},
    {"choices": [], "usage": {"prompt_tokens": 11, "completion_tokens": 4}},
    "[DONE]",
)

CLAUDE_EVENTS = [
    {
        "type": "message_start",
        "message": {
            "model": "claude-opus-5-5",
            "usage": {"input_tokens": 10, "cache_read_input_tokens": 90, "output_tokens": 1},
        },
    },
    {"type": "content_block_start", "index": 0, "content_block": {"type": "thinking"}},
    {
        "type": "content_block_delta",
        "index": 0,
        "delta": {"type": "signature_delta", "signature": "x"},
    },
    {"type": "content_block_start", "index": 1, "content_block": {"type": "text"}},
    {"type": "content_block_delta", "index": 1, "delta": {"type": "text_delta", "text": "Chào"}},
    {
        "type": "message_delta",
        "delta": {"stop_reason": "end_turn"},
        "usage": {"output_tokens": 30},
    },
    {"type": "message_stop"},
]


def test_openai_stream():
    seen = []
    client = OpenAICompatClient("m", transport=transport(OPENAI_OK, seen=seen))
    result = client.complete(USER, system="ngắn gọn")
    assert result.text == "Xin chào"
    assert result.stop_reason == "stop"
    assert (result.input_tokens, result.output_tokens) == (11, 4)
    body = json.loads(seen[0].content)
    assert seen[0].url.path == "/v1/chat/completions"
    assert body["messages"][0] == {"role": "system", "content": "ngắn gọn"}
    assert "temperature" not in body
    assert "authorization" not in seen[0].headers


def test_openai_temperature_zero_is_sent():
    seen = []
    client = OpenAICompatClient("m", transport=transport(OPENAI_OK, seen=seen))
    client.complete(USER, temperature=0.0)
    assert json.loads(seen[0].content)["temperature"] == 0.0


def test_timing_uses_first_visible_text():
    client = OpenAICompatClient("m", transport=transport(OPENAI_OK), clock=ticking_clock())
    r = client.complete(USER)
    assert r.ttft_s is not None and r.gen_s is not None
    assert 0 < r.ttft_s < r.total_s
    assert r.tps == pytest.approx(4 / r.gen_s)


def test_claude_stream():
    seen = []
    client = AnthropicClient(
        api_key="test-key",
        effort="low",
        transport=transport(sse(*CLAUDE_EVENTS), seen=seen),
        clock=ticking_clock(),
    )
    r = client.complete(USER, system="s")
    assert (r.text, r.stop_reason) == ("Chào", "end_turn")
    assert (r.input_tokens, r.output_tokens) == (100, 30)
    # Model bắt đầu sinh (khối thinking) trước khi có chữ đầu tiên.
    assert r.ttft_s is not None and r.gen_s is not None and r.gen_s > r.total_s - r.ttft_s
    request = seen[0]
    assert str(request.url) == "https://api.anthropic.com/v1/messages"
    assert request.headers["x-api-key"] == "test-key"
    assert request.headers["anthropic-version"] == "2026-10-21"
    body = json.loads(request.content)
    assert body["system"] == "s"
    assert body["output_config"] == {"effort": "low"}
    assert "temperature" not in body


def test_claude_bearer_token():
    seen = []
    client = AnthropicClient(auth_token="t", transport=transport(sse(*CLAUDE_EVENTS), seen=seen))
    client.complete(USER)
    assert seen[0].headers["authorization"] == "Bearer t"
    assert "x-api-key" not in seen[0].headers


def test_claude_rejects_temperature_before_sending():
    seen = []
    client = AnthropicClient(transport=transport(b"", seen=seen))
    with pytest.raises(ValueError):
        client.complete(USER, temperature=0.0)
    assert seen == []


@pytest.mark.parametrize(
    "client",
    [
        OpenAICompatClient("m", transport=transport(sse(*[{"choices": []}]))),
        AnthropicClient(transport=transport(sse(*CLAUDE_EVENTS[:-1]))),
    ],
    ids=["openai", "claude"],
)
def test_truncated_stream_is_error(client):
    with pytest.raises(StreamTruncated):
        client.complete(USER)


def test_error_event_and_http_status():
    body = sse({"type": "error", "error": {"type": "overloaded_error"}})
    with pytest.raises(LLMError, match="overloaded"):
        AnthropicClient(transport=transport(body)).complete(USER)
    with pytest.raises(LLMError, match="429"):
        OpenAICompatClient("m", transport=transport(b"slow down", status=429)).complete(USER)


def test_network_error_is_wrapped():
    def handler(request):
        raise httpx.ConnectError("refused", request=request)

    client = OpenAICompatClient("m", transport=httpx.MockTransport(handler))
    with pytest.raises(LLMError, match="ConnectError"):
        client.complete(USER)


def test_cost():
    c = Completion("", "m", None, 1_000_000, 500_000, None, None, 1.0)
    assert cost_usd(c, Price(2.0, 10.0)) == pytest.approx(7.0)
    assert cost_usd(Completion("", "m", None, None, 5, None, None, 1.0), Price(1, 1)) is None
