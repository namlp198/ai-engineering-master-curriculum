import asyncio
import json
import logging
from pathlib import Path

import httpx
import pytest
from app import create_app
from gateway import Price, ProviderError, Reply, Router, Usage
from prompt_registry import Registry
from sessions import Owner, SessionStore

PROMPTS = Path(__file__).resolve().parents[1] / "prompts"
TOKENS = {"tok-alice": Owner("t1", "alice"), "tok-bob": Owner("t1", "bob")}
GOOD = json.dumps(
    {
        "answer": "ok",
        "confidence": "low",
        "missing_critical_info": [],
        "assumptions": [],
        "uncertainty_notes": [],
        "follow_up_questions": [],
    }
)


class Model:
    name = "fake"

    def __init__(self, text=GOOD, error=None, delay=0.0):
        self.text, self.error, self.delay = text, error, delay
        self.seen = []

    async def complete(self, system, messages, schema, max_tokens):
        self.seen.append((system, list(messages)))
        await asyncio.sleep(self.delay)
        if self.error:
            raise self.error
        return Reply(self.text, "fake-1", "end_turn", Usage(100, 0, 10))


def app_for(model, **router_kw):
    return create_app(
        Router(model, **router_kw),
        Registry(PROMPTS),
        SessionStore(),
        TOKENS,
        {"fake-1": Price(1, 0, 2)},
    )


def scenario(app, steps):
    async def main():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await steps(client)

    return asyncio.run(main())


def auth(user="alice"):
    return {"Authorization": f"Bearer tok-{user}"}


async def new_session(client, user="alice"):
    return (await client.post("/v1/sessions", headers=auth(user))).json()["session_id"]


def test_published_prompts_are_locked():
    assert Registry(PROMPTS).verify() == []


def test_answer_envelope_and_history():
    model = Model()

    async def steps(c):
        sid = await new_session(c)
        url = f"/v1/sessions/{sid}/messages"
        first = await c.post(url, headers=auth(), json={"message": "DỮ-LIỆU-1"})
        await c.post(url, headers=auth(), json={"message": "DỮ-LIỆU-2"})
        return first, await c.get(url, headers=auth())

    first, history = scenario(app_for(model), steps)
    body = first.json()
    assert first.status_code == 200
    assert body["model_id"] == "fake-1" and body["prompt_version"].startswith("assistant@v1+")
    assert body["schema_version"] == "1"
    assert len(history.json()["messages"]) == 4
    system, messages = model.seen[-1]
    assert "DỮ-LIỆU" not in system  # dữ liệu người dùng không trộn vào system
    assert messages[-1]["content"].startswith("<user_question>")


def test_no_cross_user_access():
    model = Model()

    async def steps(c):
        sid = await new_session(c, "alice")
        url = f"/v1/sessions/{sid}"
        await c.post(f"{url}/messages", headers=auth(), json={"message": "bí mật"})
        return [
            await c.get(f"{url}/messages", headers=auth("bob")),
            await c.post(f"{url}/messages", headers=auth("bob"), json={"message": "x"}),
            await c.post(f"{url}/stream", headers=auth("bob"), json={"message": "x"}),
            await c.get("/v1/sessions/khong-co/messages", headers=auth("bob")),
        ]

    responses = scenario(app_for(model), steps)
    assert [r.status_code for r in responses] == [404] * 4
    assert len({r.json()["error"]["code"] for r in responses}) == 1
    assert len(model.seen) == 1


@pytest.mark.parametrize(
    "headers", [{}, {"Authorization": "Bearer sai"}, {"Authorization": "tok-alice"}]
)
def test_authentication(headers):
    async def steps(c):
        return await c.post("/v1/sessions", headers=headers)

    assert scenario(app_for(Model()), steps).status_code == 401


def test_invalid_request_does_not_echo_input():
    async def steps(c):
        sid = await new_session(c)
        return await c.post(
            f"/v1/sessions/{sid}/messages",
            headers=auth(),
            json={"message": "hi", "role": "system-SECRETVALUE"},
        )

    response = scenario(app_for(Model()), steps)
    assert response.status_code == 422
    assert "SECRETVALUE" not in response.text


@pytest.mark.parametrize(
    ("model", "status", "code"),
    [
        (Model(text="không phải JSON"), 502, "invalid_output"),
        (Model(error=ProviderError("HTTP 500", True)), 504, "upstream_unavailable"),
        (Model(delay=30), 504, "upstream_unavailable"),
    ],
)
def test_failures_are_structured_and_not_saved(model, status, code):
    async def steps(c):
        sid = await new_session(c)
        url = f"/v1/sessions/{sid}/messages"
        response = await c.post(url, headers=auth(), json={"message": "q"})
        return response, await c.get(url, headers=auth())

    response, history = scenario(app_for(model, total_timeout=0.1), steps)
    assert response.status_code == status
    assert response.json()["error"]["code"] == code
    assert history.json()["messages"] == []


def test_stream_sends_status_then_validated_result():
    async def steps(c):
        sid = await new_session(c)
        return await c.post(f"/v1/sessions/{sid}/stream", headers=auth(), json={"message": "q"})

    text = scenario(app_for(Model()), steps).text
    events = [line.split(": ", 1)[1] for line in text.splitlines() if line.startswith("event:")]
    assert events == ["status", "result"]


def test_logs_have_version_and_cost_but_no_pii(caplog):
    async def steps(c):
        sid = await new_session(c)
        message = "gửi cho a.b@example.com, khóa sk-FAKEfakeFAKEfake0000"
        await c.post(f"/v1/sessions/{sid}/messages", headers=auth(), json={"message": message})

    with caplog.at_level(logging.INFO, logger="assistant"):
        scenario(app_for(Model()), steps)
    (record,) = [r for r in caplog.records if r.name == "assistant"]
    line = record.getMessage()
    event = json.loads(line)
    assert event["prompt_version"].startswith("assistant@v1+")
    assert event["cost_usd"] == pytest.approx(0.00012)
    for secret in ("a.b@example.com", "sk-FAKE", "tok-alice"):
        assert secret not in line
