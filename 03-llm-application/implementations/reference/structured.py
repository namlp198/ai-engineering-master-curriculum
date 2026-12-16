"""Ép đầu ra đúng hợp đồng: kiểm tra, sửa có giới hạn, thất bại an toàn (LAB-03-02)."""

import re
from dataclasses import dataclass

from answer_schema import AssistantAnswer, api_schema
from gateway import Messages, Reply, Router
from pydantic import ValidationError

MAX_REPAIR = 2
_FENCE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)


class OutputFailure(Exception):
    def __init__(self, code: str, replies: list[Reply]) -> None:
        super().__init__(code)
        self.code = code  # "refused" | "truncated" | "invalid_output"
        self.replies = replies  # vẫn phải tính tiền các lần thất bại


@dataclass(frozen=True)
class Result:
    answer: AssistantAnswer
    replies: list[Reply]

    @property
    def repaired(self) -> bool:
        return len(self.replies) > 1


def check(reply: Reply) -> tuple[AssistantAnswer | None, str, str]:
    """(câu trả lời, mã lỗi, mô tả lỗi để gửi lại model)."""
    if reply.stop_reason in ("refusal", "content_filter"):
        return None, "refused", ""
    if reply.stop_reason in ("max_tokens", "length"):
        return None, "truncated", "Câu trả lời bị cắt vì quá dài. Trả lời ngắn hơn nhiều."
    fenced = _FENCE.match(reply.text)
    text = fenced[1] if fenced else reply.text
    try:
        return AssistantAnswer.model_validate_json(text), "", ""
    except ValidationError as exc:
        # include_input=False: không lặp lại nội dung sai vào prompt sửa.
        detail = "; ".join(
            f"{'.'.join(map(str, e['loc'])) or 'json'}: {e['msg']}"
            for e in exc.errors(include_input=False, include_url=False)
        )
        return None, "invalid_output", f"JSON không đạt: {detail}. Trả lại đúng một JSON."


async def generate(
    router: Router,
    system: str,
    messages: Messages,
    max_repair: int = MAX_REPAIR,
    max_tokens: int = 16000,
) -> Result:
    deadline = router.deadline()  # một trần chung cho cả các lần sửa
    messages = list(messages)
    replies: list[Reply] = []
    code = "invalid_output"
    for _ in range(max_repair + 1):
        reply = await router.complete(system, messages, api_schema(), max_tokens, deadline)
        replies.append(reply)
        answer, code, detail = check(reply)
        if answer is not None:
            return Result(answer, replies)
        if code == "refused":
            break
        if reply.text:
            messages.append({"role": "assistant", "content": reply.text})
        messages.append({"role": "user", "content": detail})
    raise OutputFailure(code, replies)
