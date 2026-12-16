"""Technical Assistant API: REST và SSE (LAB-03-04).

    uv run python 03-llm-application/implementations/reference/app.py

Biến môi trường: WB_API_TOKENS="token:tenant:user,..." (bắt buộc); ít nhất một trong
ANTHROPIC_API_KEY / ANTHROPIC_AUTH_TOKEN hoặc WB_LOCAL_MODEL (kèm WB_LOCAL_URL nếu cần).
"""

import asyncio
import json
import logging
import os
import secrets
import uuid
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Annotated

from answer_schema import SCHEMA_VERSION
from fastapi import Depends, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from gateway import (
    AllProvidersFailed,
    AnthropicProvider,
    OpenAICompatProvider,
    Price,
    Provider,
    ProviderError,
    Reply,
    Router,
    cost_usd,
)
from prompt_registry import Registry, as_data
from pydantic import BaseModel, ConfigDict, Field
from redact import redact
from sessions import Owner, SessionNotFound, SessionStore
from structured import OutputFailure, generate

log = logging.getLogger("assistant")
HISTORY_CHARS = 24_000
PROMPTS = Path(__file__).resolve().parents[1] / "prompts"


class Ask(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=8000)


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        self.status, self.code, self.message = status, code, message


def error_body(code: str, message: str, request_id: str) -> dict:
    return {"error": {"code": code, "message": message, "request_id": request_id}}


def log_event(event: dict) -> None:
    log.info(json.dumps(redact(event), ensure_ascii=False))


def create_app(
    router: Router,
    registry: Registry,
    store: SessionStore,
    tokens: dict[str, Owner],
    prices: dict[str, Price] | None = None,
) -> FastAPI:
    app = FastAPI(title="Technical Assistant")
    prices = prices or {}

    def owner_of(authorization: Annotated[str | None, Header()] = None) -> Owner:
        scheme, _, token = (authorization or "").partition(" ")
        if scheme.lower() == "bearer":
            for known, owner in tokens.items():
                if secrets.compare_digest(token.encode(), known.encode()):
                    return owner
        raise ApiError(401, "unauthorized", "thiếu hoặc sai token")

    @app.exception_handler(ApiError)
    async def on_api_error(request: Request, exc: ApiError) -> JSONResponse:
        body = error_body(exc.code, exc.message, uuid.uuid4().hex)
        return JSONResponse(body, status_code=exc.status)

    @app.exception_handler(SessionNotFound)
    async def on_missing(request: Request, exc: SessionNotFound) -> JSONResponse:
        body = error_body("session_not_found", "không có session này", uuid.uuid4().hex)
        return JSONResponse(body, status_code=404)

    @app.exception_handler(RequestValidationError)
    async def on_invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Không trả lại input trong lỗi.
        body = error_body("invalid_request", "request không đúng schema", uuid.uuid4().hex)
        return JSONResponse(body, status_code=422)

    def account(replies: list[Reply]) -> dict:
        costs = [cost_usd(r.usage, prices[r.model]) if r.model in prices else None for r in replies]
        return {
            "attempts": len(replies),
            "usage": [r.usage.__dict__ for r in replies],
            "cost_usd": None if None in costs or not costs else sum(c for c in costs if c),
        }

    async def answer(owner: Owner, session_id: str, message: str, request_id: str) -> dict:
        session = store.get(owner, session_id)
        async with session.lock:  # hai request cùng session không được xen lượt
            prompt = registry.get("assistant")
            question = as_data("user_question", message)
            history = store.window(owner, session_id, HISTORY_CHARS)
            event = {
                "request_id": request_id,
                "tenant_id": owner.tenant_id,
                "user_id": owner.user_id,
                "prompt_version": prompt.id,
                "question": message[:200],
            }
            try:
                result = await generate(
                    router, prompt.text, [*history, {"role": "user", "content": question}]
                )
            except OutputFailure as exc:
                log_event({**event, "outcome": exc.code, **account(exc.replies)})
                raise ApiError(502, exc.code, "model không trả được kết quả hợp lệ") from exc
            except (AllProvidersFailed, ProviderError) as exc:
                log_event({**event, "outcome": "upstream_error", "detail": str(exc)})
                raise ApiError(504, "upstream_unavailable", "không gọi được model") from exc
            final = result.replies[-1]
            store.add_turn(owner, session_id, question, result.answer.model_dump_json())
            totals = account(result.replies)
            log_event({**event, "outcome": "ok", "model_id": final.model, **totals})
            return {
                **result.answer.model_dump(),
                "schema_version": SCHEMA_VERSION,
                "prompt_version": prompt.id,
                "model_id": final.model,
                "request_id": request_id,
            }

    @app.post("/v1/sessions", status_code=201)
    async def create_session(owner: Annotated[Owner, Depends(owner_of)]) -> dict:
        return {"session_id": store.create(owner)}

    @app.get("/v1/sessions/{session_id}/messages")
    async def history(session_id: str, owner: Annotated[Owner, Depends(owner_of)]) -> dict:
        return {"messages": store.window(owner, session_id, HISTORY_CHARS)}

    @app.post("/v1/sessions/{session_id}/messages")
    async def ask(session_id: str, body: Ask, owner: Annotated[Owner, Depends(owner_of)]) -> dict:
        return await answer(owner, session_id, body.message, uuid.uuid4().hex)

    @app.post("/v1/sessions/{session_id}/stream")
    async def stream(
        session_id: str, body: Ask, owner: Annotated[Owner, Depends(owner_of)]
    ) -> StreamingResponse:
        store.get(owner, session_id)  # 404 phải trả trước khi mở stream
        request_id = uuid.uuid4().hex

        def sse(name: str, data: dict) -> str:
            return f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

        async def events() -> AsyncIterator[str]:
            # Chỉ gửi tiến độ; không gửi chữ chưa qua validator.
            yield sse("status", {"stage": "generating", "request_id": request_id})
            task = asyncio.create_task(answer(owner, session_id, body.message, request_id))
            try:
                yield sse("result", await task)
            except ApiError as exc:
                yield sse("error", error_body(exc.code, exc.message, request_id))
            finally:
                task.cancel()  # client ngắt kết nối thì hủy lời gọi model

        return StreamingResponse(events(), media_type="text/event-stream")

    return app


def providers_from_env() -> list[Provider]:
    """Claude là chính nếu có khóa; model local là dự phòng, hoặc là chính nếu không có khóa."""
    providers: list[Provider] = []
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    auth_token = os.environ.get("ANTHROPIC_AUTH_TOKEN")
    if api_key or auth_token:
        providers.append(AnthropicProvider(api_key=api_key, auth_token=auth_token))
    model = os.environ.get("WB_LOCAL_MODEL")
    if model:
        url = os.environ.get("WB_LOCAL_URL", "http://localhost:11434/v1")
        providers.append(OpenAICompatProvider(model, base_url=url))
    if not providers:
        raise SystemExit("Đặt ANTHROPIC_API_KEY/ANTHROPIC_AUTH_TOKEN hoặc WB_LOCAL_MODEL")
    return providers


def build_from_env() -> FastAPI:
    raw = os.environ.get("WB_API_TOKENS", "")
    tokens = {}
    for entry in filter(None, raw.split(",")):
        token, tenant, user = entry.split(":")
        tokens[token] = Owner(tenant, user)
    if not tokens:
        raise SystemExit('Đặt WB_API_TOKENS="token:tenant:user"')
    providers = providers_from_env()
    router = Router(providers[0], providers[1] if len(providers) > 1 else None)
    return create_app(router, Registry(PROMPTS), SessionStore(), tokens)


if __name__ == "__main__":
    import uvicorn

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    uvicorn.run(build_from_env(), host="127.0.0.1", port=8000)
