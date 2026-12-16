"""Che PII và secret trước khi ghi log (LAB-03-03).

Regex chỉ bắt được dạng đã biết; không thay cho việc đừng log thứ không cần.
"""

import re
from typing import Any

PATTERNS = [
    ("JWT", re.compile(r"\beyJ[\w-]+\.[\w-]+\.[\w-]+")),
    ("KEY", re.compile(r"\bsk-[A-Za-z0-9_-]{16,}")),
    ("TOKEN", re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]{8,}=*", re.IGNORECASE)),
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")),
    ("PHONE", re.compile(r"(?<![\w+])(?:\+84|0)\d{9}\b")),
    ("NATIONAL_ID", re.compile(r"\b\d{12}\b")),
]
_SECRET_KEYS = re.compile(r"authorization|api[_-]?key|password|secret|token$", re.IGNORECASE)


def redact(value: Any, key: str = "") -> Any:
    if key and _SECRET_KEYS.search(key):
        return "[SECRET]"
    if isinstance(value, dict):
        return {k: redact(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(v) for v in value]
    if isinstance(value, str):
        for label, pattern in PATTERNS:
            value = pattern.sub(f"[{label}]", value)
    return value
