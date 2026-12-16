import asyncio
import json

from gateway import ProviderError, Reply, Router, Usage
from smoke_eval import evaluate, passed

GOOD = json.dumps(
    {
        "answer": "Dùng RCC_AHB1ENR",
        "confidence": "low",
        "missing_critical_info": [],
        "assumptions": [],
        "uncertainty_notes": [],
        "follow_up_questions": [],
    }
)
ITEMS = [{"question": "q", "expected": ["rcc_ahb1enr"]}] * 3


class Scripted:
    name = "s"

    def __init__(self, *replies):
        self.replies = list(replies)

    async def complete(self, system, messages, schema, max_tokens):
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return Reply(reply, "m", "end_turn", Usage())


def test_report_separates_repair_and_infrastructure_errors():
    provider = Scripted(GOOD, "sai", GOOD, ProviderError("HTTP 500", True))
    report = asyncio.run(evaluate(Router(provider), "s", ITEMS))
    assert report["errors"] == 1
    assert report["valid_first"] == 0.5
    assert report["valid_final"] == 1.0
    assert not passed(report, 0.99, 0.5)  # còn lỗi hạ tầng thì không kết luận là đạt
    assert passed({**report, "errors": 0}, 0.99, 0.5)


def test_forbidden_answer_is_wrong():
    items = [{"question": "q", "expected": ["rcc"], "forbidden": ["ahb1"]}]
    report = asyncio.run(evaluate(Router(Scripted(GOOD)), "s", items))
    assert report["accuracy"] == 0.0
