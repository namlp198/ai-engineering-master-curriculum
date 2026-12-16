"""Một giao diện cho nhiều provider, có timeout phân tầng và fallback (LAB-03-01)."""

import asyncio
from dataclasses import dataclass, replace
from typing import Protocol

import httpx

ANTHROPIC_VERSION = "2026-10-21"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
Messages = list[dict[str, str]]


@dataclass(frozen=True)
class Usage:
    input_tokens: int | None = None  # không tính phần đọc từ cache
    cached_input_tokens: int | None = None
    output_tokens: int | None = None  # gồm cả reasoning
    reasoning_tokens: int | None = None


@dataclass(frozen=True)
class Price:
    """USD / 1 triệu token. Lấy từ bảng giá hiện hành."""

    input: float
    cached_input: float
    output: float


def cost_usd(usage: Usage, price: Price) -> float | None:
    if usage.input_tokens is None or usage.output_tokens is None:
        return None
    return (
        usage.input_tokens * price.input
        + (usage.cached_input_tokens or 0) * price.cached_input
        + usage.output_tokens * price.output
    ) / 1e6


@dataclass(frozen=True)
class Reply:
    text: str
    model: str
    stop_reason: str | None
    usage: Usage
    provider: str = ""


class ProviderError(Exception):
    def __init__(self, message: str, retryable: bool) -> None:
        super().__init__(message)
        self.retryable = retryable  # True: thử provider khác có ý nghĩa


class AllProvidersFailed(Exception):
    pass


class Provider(Protocol):
    name: str

    async def complete(
        self, system: str, messages: Messages, schema: dict, max_tokens: int
    ) -> Reply: ...


class _HttpProvider:
    def __init__(
        self,
        name: str,
        base_url: str,
        headers: dict[str, str],
        transport: httpx.AsyncBaseTransport | None,
    ) -> None:
        self.name = name
        # Timeout do Router quản; đặt ở đây chỉ để chặn trường hợp treo vô hạn.
        self.http = httpx.AsyncClient(
            base_url=base_url, headers=headers, transport=transport, timeout=600.0
        )

    async def aclose(self) -> None:
        await self.http.aclose()

    async def _post(self, path: str, body: dict) -> dict:
        try:
            response = await self.http.post(path, json=body)
        except httpx.HTTPError as exc:
            raise ProviderError(f"{type(exc).__name__}", retryable=True) from exc
        code = response.status_code
        if code != 200:
            # Không đưa body vào thông báo: có thể lặp lại dữ liệu người dùng.
            raise ProviderError(f"HTTP {code}", retryable=code == 429 or code >= 500)
        try:
            return response.json()
        except ValueError as exc:
            raise ProviderError("phản hồi không phải JSON", retryable=True) from exc


class AnthropicProvider(_HttpProvider):
    def __init__(
        self,
        model: str = "claude-opus-5-5",
        api_key: str | None = None,
        auth_token: str | None = None,
        effort: str = "low",
        fallbacks: bool = True,
        base_url: str = "https://api.anthropic.com",
        transport: httpx.AsyncBaseTransport | None = None,
        name: str = "anthropic",
    ) -> None:
        headers = {"anthropic-version": ANTHROPIC_VERSION}
        if api_key:
            headers["x-api-key"] = api_key
        elif auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"
        if fallbacks:
            headers["anthropic-beta"] = FALLBACK_BETA
        super().__init__(name, base_url, headers, transport)
        self.model = model
        self.effort = effort
        self.fallbacks = fallbacks

    async def complete(
        self, system: str, messages: Messages, schema: dict, max_tokens: int
    ) -> Reply:
        body: dict = {
            "model": self.model,
            "max_tokens": max_tokens,
            "system": system,
            "messages": messages,
            "output_config": {
                "effort": self.effort,
                "format": {"type": "json_schema", "schema": schema},
            },
        }
        if self.fallbacks:
            body["fallbacks"] = "default"
        data = await self._post("/v1/messages", body)
        usage = data.get("usage") or {}
        uncached = usage.get("input_tokens")
        if uncached is not None:
            uncached += usage.get("cache_creation_input_tokens") or 0
        details = usage.get("output_tokens_details") or {}
        text = "".join(
            b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"
        )
        return Reply(
            text,
            data.get("model", self.model),
            data.get("stop_reason"),
            Usage(
                uncached,
                usage.get("cache_read_input_tokens"),
                usage.get("output_tokens"),
                details.get("thinking_tokens"),
            ),
        )


class OpenAICompatProvider(_HttpProvider):
    def __init__(
        self,
        model: str,
        base_url: str = "http://localhost:11434/v1",
        api_key: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        name: str = "local",
    ) -> None:
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        super().__init__(name, base_url, headers, transport)
        self.model = model

    async def complete(
        self, system: str, messages: Messages, schema: dict, max_tokens: int
    ) -> Reply:
        body = {
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, *messages],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "answer", "schema": schema, "strict": True},
            },
        }
        data = await self._post("chat/completions", body)
        try:
            choice = data["choices"][0]
            text = choice["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("phản hồi thiếu choices", retryable=True) from exc
        usage = data.get("usage") or {}
        prompt = usage.get("prompt_tokens")
        cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
        return Reply(
            text,
            data.get("model", self.model),
            choice.get("finish_reason"),
            Usage(
                None if prompt is None else prompt - (cached or 0),
                cached,
                usage.get("completion_tokens"),
                (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
            ),
        )


class Router:
    """primary_timeout cho nhà cung cấp chính; total_timeout là trần cho cả request.

    Hủy (client ngắt kết nối) được truyền thẳng xuống lời gọi HTTP đang chạy.
    """

    def __init__(
        self,
        primary: Provider,
        fallback: Provider | None = None,
        primary_timeout: float = 20.0,
        total_timeout: float = 40.0,
    ) -> None:
        self.providers = [p for p in (primary, fallback) if p is not None]
        self.primary_timeout = primary_timeout
        self.total_timeout = total_timeout

    def deadline(self) -> float:
        return asyncio.get_running_loop().time() + self.total_timeout

    async def complete(
        self,
        system: str,
        messages: Messages,
        schema: dict,
        max_tokens: int = 16000,
        deadline: float | None = None,
    ) -> Reply:
        loop = asyncio.get_running_loop()
        deadline = self.deadline() if deadline is None else deadline
        failures = []
        for index, provider in enumerate(self.providers):
            budget = deadline - loop.time()
            if budget <= 0:
                failures.append(f"{provider.name}: hết thời gian")
                break
            if index == 0 and len(self.providers) > 1:
                budget = min(budget, self.primary_timeout)
            try:
                async with asyncio.timeout(budget):
                    reply = await provider.complete(system, messages, schema, max_tokens)
                return replace(reply, provider=provider.name)
            except TimeoutError:
                failures.append(f"{provider.name}: timeout")
            except ProviderError as exc:
                if not exc.retryable:
                    raise
                failures.append(f"{provider.name}: {exc}")
        raise AllProvidersFailed("; ".join(failures))
