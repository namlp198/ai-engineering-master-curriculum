"""HTTP client bất đồng bộ: retry có phân loại, full jitter, Retry-After, SSE, tắt êm."""

import asyncio
import logging
import random
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any

import httpx
from wb_config import Settings
from wb_logging import bind_correlation_id, correlation_id

log = logging.getLogger("wb.client")

_IDEMPOTENT = {"GET", "HEAD", "PUT", "DELETE", "OPTIONS"}
DONE = "[DONE]"


class ClientError(Exception):
    """Lỗi gốc của client."""


class PermanentError(ClientError):
    def __init__(self, status: int) -> None:
        super().__init__(f"HTTP {status}: không retry")
        self.status = status


class RetriesExhausted(ClientError):
    def __init__(self, attempts: int, reason: str) -> None:
        super().__init__(f"thất bại sau {attempts} lần: {reason}")
        self.attempts = attempts
        self.reason = reason


class StreamTruncated(ClientError):
    """Stream kết thúc trước khi nhận tín hiệu hoàn tất."""


class ShuttingDown(ClientError):
    """Client đang tắt, không nhận request mới."""


def parse_retry_after(value: str | None) -> float | None:
    if not value:
        return None
    value = value.strip()
    if value.isdigit():
        return float(value)
    try:
        when = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    return max(0.0, (when - datetime.now(UTC)).total_seconds())


class ResilientClient:
    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        sleep: Callable[[float], Awaitable[Any]] = asyncio.sleep,
        rng: random.Random | None = None,
    ) -> None:
        headers = {}
        if settings.api_key:
            headers["Authorization"] = f"Bearer {settings.api_key.get_secret_value()}"
        self._settings = settings
        self._sleep = sleep
        self._rng = rng or random.Random()
        self._tasks: set[asyncio.Task[Any]] = set()
        self._closing = False
        self._http = httpx.AsyncClient(
            base_url=settings.base_url,
            headers=headers,
            transport=transport,
            timeout=httpx.Timeout(settings.read_timeout, connect=settings.connect_timeout),
        )

    async def __aenter__(self) -> "ResilientClient":
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.shutdown()

    def _delay(self, attempt: int, retry_after: float | None) -> float:
        if retry_after is not None:
            return retry_after
        ceiling = min(self._settings.backoff_cap, self._settings.backoff_base * 2 ** (attempt - 1))
        return self._rng.uniform(0, ceiling)

    def _track(self) -> asyncio.Task[Any]:
        if self._closing:
            raise ShuttingDown("client đang tắt")
        task = asyncio.current_task()
        assert task is not None
        self._tasks.add(task)
        return task

    async def _backoff(self, attempt: int, reason: str, retry_after: float | None) -> None:
        if retry_after is not None and retry_after > self._settings.max_retry_after:
            raise RetriesExhausted(attempt, f"Retry-After {retry_after:.0f}s vượt trần")
        if attempt >= self._settings.max_attempts:
            raise RetriesExhausted(attempt, reason)
        delay = self._delay(attempt, retry_after)
        log.warning(
            "retry",
            extra={"fields": {"attempt": attempt, "reason": reason, "delay_s": round(delay, 3)}},
        )
        await self._sleep(delay)

    async def request(
        self, method: str, url: str, *, idempotency_key: str | None = None, **kwargs: Any
    ) -> httpx.Response:
        method = method.upper()
        safe = method in _IDEMPOTENT or idempotency_key is not None
        if idempotency_key:
            kwargs["headers"] = {**kwargs.get("headers", {}), "Idempotency-Key": idempotency_key}
        task = self._track()
        try:
            with bind_correlation_id() as cid:
                kwargs["headers"] = {**kwargs.get("headers", {}), "X-Correlation-ID": cid}
                attempt = 0
                while True:
                    attempt += 1
                    retry_after = None
                    try:
                        response = await self._http.request(method, url, **kwargs)
                    except httpx.TransportError as error:
                        # Chưa kết nối được thì server chưa nhận gì: retry luôn an toàn.
                        unsent = isinstance(error, (httpx.ConnectError, httpx.ConnectTimeout))
                        if not (safe or unsent):
                            raise RetriesExhausted(attempt, type(error).__name__) from error
                        reason = type(error).__name__
                    else:
                        status = response.status_code
                        if status < 400:
                            log.info("ok", extra={"fields": {"attempt": attempt, "status": status}})
                            return response
                        if status != 429 and (status < 500 or not safe):
                            raise PermanentError(status)
                        reason = f"HTTP {status}"
                        retry_after = parse_retry_after(response.headers.get("Retry-After"))
                    await self._backoff(attempt, reason, retry_after)
        finally:
            self._tasks.discard(task)

    async def stream_sse(self, url: str) -> AsyncIterator[str]:
        """Phát từng trường data. Chỉ retry khi chưa phát gì cho caller."""
        task = self._track()
        # Không giữ ContextVar qua yield: chỉ bind quanh đoạn ghi log.
        cid = correlation_id.get() or uuid.uuid4().hex
        try:
            attempt = 0
            while True:
                attempt += 1
                emitted = False
                retry_after = None
                try:
                    async with self._http.stream(
                        "GET", url, headers={"X-Correlation-ID": cid}
                    ) as response:
                        status = response.status_code
                        if status >= 400 and status != 429 and status < 500:
                            raise PermanentError(status)
                        if status >= 400:
                            reason = f"HTTP {status}"
                            retry_after = parse_retry_after(response.headers.get("Retry-After"))
                        else:
                            async for line in response.aiter_lines():
                                if not line.startswith("data:"):
                                    continue
                                data = line[5:].removeprefix(" ")
                                if data == DONE:
                                    return
                                emitted = True
                                yield data
                            raise StreamTruncated("stream đóng trước [DONE]")
                except (httpx.TransportError, StreamTruncated) as error:
                    if emitted:
                        raise StreamTruncated(str(error)) from error
                    reason = type(error).__name__
                with bind_correlation_id(cid):
                    await self._backoff(attempt, reason, retry_after)
        finally:
            self._tasks.discard(task)

    async def shutdown(self, grace_s: float = 5.0) -> None:
        """Ngừng nhận việc mới, chờ việc dở tối đa grace_s rồi hủy."""
        self._closing = True
        pending = {t for t in self._tasks if t is not asyncio.current_task()}
        if pending:
            _, still_running = await asyncio.wait(pending, timeout=grace_s)
            for t in still_running:
                t.cancel()
            await asyncio.gather(*still_running, return_exceptions=True)
        await self._http.aclose()
