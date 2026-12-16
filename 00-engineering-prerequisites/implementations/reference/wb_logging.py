"""Structured JSON logging có correlation_id và che secret."""

import json
import logging
import re
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any, TextIO

correlation_id: ContextVar[str | None] = ContextVar("correlation_id", default=None)

_SECRET_KEYS = re.compile(r"authorization|api[_-]?key|token|password|secret", re.IGNORECASE)
_SECRET_VALUES = re.compile(r"(sk-[A-Za-z0-9_-]{16,}|Bearer\s+[A-Za-z0-9._-]{8,})")
# Bộ đếm token không phải secret.
_SAFE_KEYS = {"input_tokens", "output_tokens", "total_tokens"}


def redact(value: Any, key: str = "") -> Any:
    if key and key not in _SAFE_KEYS and _SECRET_KEYS.search(key):
        return "***"
    if isinstance(value, dict):
        return {k: redact(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(v) for v in value]
    if isinstance(value, str):
        return _SECRET_VALUES.sub("***", value)
    return value


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": redact(record.getMessage()),
            "correlation_id": correlation_id.get(),
        }
        fields = getattr(record, "fields", None)
        if fields:
            entry["fields"] = redact(fields)
        if record.exc_info:
            entry["exception"] = redact(self.formatException(record.exc_info))
        return json.dumps(entry, ensure_ascii=False, default=str)


def configure_logging(stream: TextIO | None = None, name: str = "wb") -> logging.Logger:
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger(name)
    logger.handlers[:] = [handler]
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


@contextmanager
def bind_correlation_id(value: str | None = None) -> Iterator[str]:
    """Dùng lại id đang có; chỉ sinh id mới khi chưa có."""
    cid = value or correlation_id.get() or uuid.uuid4().hex
    token = correlation_id.set(cid)
    try:
        yield cid
    finally:
        correlation_id.reset(token)
