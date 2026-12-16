"""Adapter streaming thống nhất cho API Claude và server tương thích OpenAI (LAB-02-03).

Cố ý không tự retry: retry ngầm làm sai số đo độ trễ. Ai gọi thì quyết định.
"""

import json
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass

import httpx

# Phiên bản API 2026-10-21 trả 400 nếu request có temperature, top_p hoặc top_k.
ANTHROPIC_VERSION = "2026-10-21"
Messages = list[dict[str, str]]


class LLMError(Exception):
    pass


class StreamTruncated(LLMError):
    pass


@dataclass(frozen=True)
class Completion:
    text: str
    model: str
    stop_reason: str | None
    input_tokens: int | None
    output_tokens: int | None
    ttft_s: float | None  # tới ký tự nhìn thấy đầu tiên
    gen_s: float | None  # từ lúc model bắt đầu sinh (kể cả reasoning) tới hết
    total_s: float

    @property
    def tps(self) -> float | None:
        if not self.output_tokens or not self.gen_s:
            return None
        return self.output_tokens / self.gen_s


@dataclass(frozen=True)
class Price:
    """USD cho một triệu token. Điền theo bảng giá hiện hành của nhà cung cấp."""

    input_per_mtok: float
    output_per_mtok: float


def cost_usd(c: Completion, price: Price) -> float | None:
    if c.input_tokens is None or c.output_tokens is None:
        return None
    return (c.input_tokens * price.input_per_mtok + c.output_tokens * price.output_per_mtok) / 1e6


def sse_data(lines: Iterator[str]) -> Iterator[str]:
    """Trả payload của từng dòng `data:`."""
    for line in lines:
        if line.startswith("data:"):
            yield line[5:].strip()


class _Timer:
    def __init__(self, clock: Callable[[], float]) -> None:
        self.clock = clock
        self.start = clock()
        self.gen_start: float | None = None
        self.first_text: float | None = None

    def generating(self) -> None:
        if self.gen_start is None:
            self.gen_start = self.clock()

    def text(self) -> None:
        self.generating()
        if self.first_text is None:
            self.first_text = self.clock()

    def finish(self) -> tuple[float | None, float | None, float]:
        end = self.clock()
        ttft = None if self.first_text is None else self.first_text - self.start
        gen = None if self.gen_start is None else end - self.gen_start
        return ttft, gen, end - self.start


class _Base:
    def __init__(
        self,
        model: str,
        base_url: str,
        headers: dict[str, str],
        transport: httpx.BaseTransport | None,
        timeout: float,
        clock: Callable[[], float],
    ) -> None:
        self.model = model
        self.clock = clock
        self.http = httpx.Client(
            base_url=base_url, headers=headers, transport=transport, timeout=timeout
        )

    def close(self) -> None:
        self.http.close()

    def _events(self, path: str, body: dict) -> Iterator[str]:
        try:
            with self.http.stream("POST", path, json=body) as resp:
                if resp.status_code != 200:
                    detail = resp.read().decode("utf-8", errors="replace")[:500]
                    raise LLMError(f"HTTP {resp.status_code}: {detail}")
                yield from sse_data(resp.iter_lines())
        except httpx.HTTPError as exc:
            raise LLMError(f"{type(exc).__name__}: {exc}") from exc


class OpenAICompatClient(_Base):
    """Ollama, llama.cpp server, vLLM hoặc bất kỳ API kiểu /chat/completions."""

    def __init__(
        self,
        model: str,
        base_url: str = "http://localhost:11434/v1",
        api_key: str | None = None,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 120.0,
        max_tokens_field: str = "max_tokens",
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        super().__init__(model, base_url, headers, transport, timeout, clock)
        self.max_tokens_field = max_tokens_field

    def complete(
        self,
        messages: Messages,
        system: str | None = None,
        max_tokens: int = 1024,
        temperature: float | None = None,
    ) -> Completion:
        if system:
            messages = [{"role": "system", "content": system}, *messages]
        body: dict = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "stream_options": {"include_usage": True},
            self.max_tokens_field: max_tokens,
        }
        if temperature is not None:
            body["temperature"] = temperature

        timer = _Timer(self.clock)
        parts: list[str] = []
        stop_reason, usage, done = None, {}, False
        for data in self._events("chat/completions", body):
            if data == "[DONE]":
                done = True
                break
            chunk = json.loads(data)
            if "error" in chunk:
                raise LLMError(f"lỗi trong stream: {chunk['error']}")
            usage = chunk.get("usage") or usage
            for choice in chunk.get("choices") or []:
                delta = choice.get("delta") or {}
                if delta.get("reasoning") or delta.get("reasoning_content"):
                    timer.generating()
                if delta.get("content"):
                    timer.text()
                    parts.append(delta["content"])
                stop_reason = choice.get("finish_reason") or stop_reason
        if not done:
            raise StreamTruncated("stream kết thúc trước [DONE]")
        ttft, gen, total = timer.finish()
        return Completion(
            "".join(parts),
            self.model,
            stop_reason,
            usage.get("prompt_tokens"),
            usage.get("completion_tokens"),
            ttft,
            gen,
            total,
        )


class AnthropicClient(_Base):
    """Messages API của Claude, gọi HTTP thô để thấy rõ từng sự kiện SSE.

    Trong sản phẩm thật nên dùng SDK chính thức `anthropic`.
    """

    def __init__(
        self,
        model: str = "claude-opus-5-5",
        api_key: str | None = None,
        auth_token: str | None = None,
        base_url: str = "https://api.anthropic.com",
        effort: str | None = None,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 600.0,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        headers = {"anthropic-version": ANTHROPIC_VERSION}
        if api_key:
            headers["x-api-key"] = api_key
        elif auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"
        super().__init__(model, base_url, headers, transport, timeout, clock)
        self.effort = effort

    def complete(
        self,
        messages: Messages,
        system: str | None = None,
        max_tokens: int = 16000,
        temperature: float | None = None,
    ) -> Completion:
        if temperature is not None:
            raise ValueError("API Claude phiên bản này không nhận temperature")
        body: dict = {
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": messages,
            "stream": True,
        }
        if system:
            body["system"] = system
        if self.effort:
            body["output_config"] = {"effort": self.effort}

        timer = _Timer(self.clock)
        parts: list[str] = []
        model, stop_reason, done = self.model, None, False
        input_tokens, output_tokens = None, None
        for data in self._events("/v1/messages", body):
            event = json.loads(data)
            kind = event.get("type")
            if kind == "message_start":
                message = event["message"]
                model = message.get("model", model)
                usage = message.get("usage") or {}
                if "input_tokens" in usage:
                    # input_tokens không gồm phần ghi/đọc cache.
                    input_tokens = sum(
                        usage.get(key) or 0
                        for key in (
                            "input_tokens",
                            "cache_creation_input_tokens",
                            "cache_read_input_tokens",
                        )
                    )
            elif kind == "content_block_start":
                timer.generating()
            elif kind == "content_block_delta":
                delta = event["delta"]
                if delta.get("type") == "text_delta" and delta.get("text"):
                    timer.text()
                    parts.append(delta["text"])
            elif kind == "message_delta":
                stop_reason = event.get("delta", {}).get("stop_reason") or stop_reason
                # Số cộng dồn, lấy giá trị cuối; gồm cả token thinking.
                output_tokens = (event.get("usage") or {}).get("output_tokens", output_tokens)
            elif kind == "message_stop":
                done = True
                break
            elif kind == "error":
                raise LLMError(f"lỗi trong stream: {event.get('error')}")
        if not done:
            raise StreamTruncated("stream kết thúc trước message_stop")
        ttft, gen, total = timer.finish()
        return Completion(
            "".join(parts), model, stop_reason, input_tokens, output_tokens, ttft, gen, total
        )
