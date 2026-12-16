"""Lưu hội thoại ngoài model, cô lập theo tenant/user (LAB-03-03).

Bản trong bộ nhớ cho lab; bản thật cần kho bền và khóa ở tầng kho.
"""

import asyncio
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Owner:
    tenant_id: str
    user_id: str


class SessionNotFound(Exception):
    """Dùng chung cho: không tồn tại, hết hạn, và không phải của bạn."""


@dataclass
class Session:
    owner: Owner
    updated: float
    turns: list[tuple[str, str]] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class SessionStore:
    def __init__(self, ttl_s: float = 3600, clock: Callable[[], float] = time.monotonic) -> None:
        self.ttl_s = ttl_s
        self.clock = clock
        self._sessions: dict[str, Session] = {}

    def create(self, owner: Owner) -> str:
        session_id = uuid.uuid4().hex
        self._sessions[session_id] = Session(owner, self.clock())
        return session_id

    def get(self, owner: Owner, session_id: str) -> Session:
        session = self._sessions.get(session_id)
        if session is None or session.owner != owner:
            raise SessionNotFound
        if self.clock() - session.updated > self.ttl_s:
            del self._sessions[session_id]
            raise SessionNotFound
        return session

    def add_turn(self, owner: Owner, session_id: str, user: str, assistant: str) -> None:
        session = self.get(owner, session_id)
        session.turns.append((user, assistant))
        session.updated = self.clock()

    def window(self, owner: Owner, session_id: str, max_chars: int) -> list[dict[str, str]]:
        """Các lượt mới nhất vừa ngân sách; cắt theo cả lượt, giữ thứ tự."""
        kept: list[tuple[str, str]] = []
        used = 0
        for user, assistant in reversed(self.get(owner, session_id).turns):
            used += len(user) + len(assistant)
            if used > max_chars:
                break
            kept.append((user, assistant))
        messages = []
        for user, assistant in reversed(kept):
            messages.append({"role": "user", "content": user})
            messages.append({"role": "assistant", "content": assistant})
        return messages

    def purge(self) -> int:
        cutoff = self.clock() - self.ttl_s
        expired = [k for k, s in self._sessions.items() if s.updated < cutoff]
        for key in expired:
            del self._sessions[key]
        return len(expired)
