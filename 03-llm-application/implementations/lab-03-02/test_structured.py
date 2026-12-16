import asyncio
import json

import pytest
from answer_schema import AssistantAnswer, api_schema
from gateway import Reply, Router, Usage
from pydantic import ValidationError
from structured import OutputFailure, check, generate

GOOD = {
    "answer": "Bật bit 0 của RCC_AHB1ENR.",
    "confidence": "medium",
    "missing_critical_info": [],
    "assumptions": ["STM32F4"],
    "uncertainty_notes": [],
    "follow_up_questions": [],
}


def text(**changes):
    return json.dumps({**GOOD, **changes}, ensure_ascii=False)


class Scripted:
    name = "s"

    def __init__(self, *replies):
        self.replies = list(replies)
        self.seen = []

    async def complete(self, system, messages, schema, max_tokens):
        self.seen.append(list(messages))
        body, stop = self.replies.pop(0)
        return Reply(body, "m", stop, Usage(1, 0, 1))


def run(provider, **kw):
    return asyncio.run(generate(Router(provider), "s", [{"role": "user", "content": "q"}], **kw))


@pytest.mark.parametrize(
    "bad",
    [
        text(confidence="certain"),
        text(confidence="high", missing_critical_info=["mã chip"]),
        text(answer=""),
        text(extra=1),
        text(follow_up_questions=["?"] * 6),
        '{"answer": "cụt',
    ],
)
def test_contract_rejects(bad):
    with pytest.raises(ValidationError):
        AssistantAnswer.model_validate_json(bad)


def test_api_schema_has_only_supported_keywords():
    schema = api_schema()
    dumped = json.dumps(schema)
    assert "minLength" not in dumped and "maxItems" not in dumped
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == set(GOOD)
    assert schema["properties"]["confidence"]["enum"] == ["high", "medium", "low"]


def test_fenced_json_is_accepted():
    answer, code, _ = check(Reply(f"```json\n{text()}\n```", "m", "end_turn", Usage()))
    assert answer is not None and code == ""


def test_valid_first_time():
    result = run(Scripted((text(), "end_turn")))
    assert not result.repaired


def test_truncated_is_rejected_even_if_json_parses():
    result = run(Scripted((text(), "max_tokens"), (text(), "end_turn")))
    assert result.repaired


def test_repair_sends_the_error_back():
    provider = Scripted((text(confidence="certain"), "end_turn"), (text(), "end_turn"))
    result = run(provider)
    assert result.answer.confidence == "medium"
    feedback = provider.seen[1][-1]["content"]
    assert "confidence" in feedback and "certain" not in feedback


def test_repair_is_bounded():
    provider = Scripted(*[("sai", "end_turn")] * 5)
    with pytest.raises(OutputFailure) as info:
        run(provider)
    assert info.value.code == "invalid_output"
    assert len(info.value.replies) == 3 and len(provider.seen) == 3


def test_refusal_is_not_retried():
    provider = Scripted(("", "refusal"))
    with pytest.raises(OutputFailure) as info:
        run(provider)
    assert info.value.code == "refused"
    assert len(provider.seen) == 1
