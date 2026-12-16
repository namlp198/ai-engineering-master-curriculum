"""Hợp đồng đầu ra của trợ lý (LAB-03-02)."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

SCHEMA_VERSION = "1"
# Bộ giải mã có cấu trúc của API không hỗ trợ các ràng buộc này; Pydantic vẫn kiểm sau.
_UNSUPPORTED = ("minLength", "maxLength", "minimum", "maximum", "minItems", "maxItems", "title")


class AssistantAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    answer: str = Field(min_length=1, max_length=4000)
    confidence: Literal["high", "medium", "low"]
    missing_critical_info: list[str] = Field(max_length=10)
    assumptions: list[str] = Field(max_length=10)
    uncertainty_notes: list[str] = Field(max_length=10)
    follow_up_questions: list[str] = Field(max_length=5)

    @model_validator(mode="after")
    def _high_confidence_needs_full_info(self) -> "AssistantAnswer":
        if self.confidence == "high" and self.missing_critical_info:
            raise ValueError("confidence 'high' mâu thuẫn với missing_critical_info không rỗng")
        return self


def _clean(node: Any) -> Any:
    if isinstance(node, list):
        return [_clean(v) for v in node]
    if not isinstance(node, dict):
        return node
    out = {k: _clean(v) for k, v in node.items() if k not in _UNSUPPORTED}
    if out.get("type") == "object":
        out["additionalProperties"] = False
        out["required"] = list(out.get("properties", {}))
    return out


def api_schema() -> dict:
    return _clean(AssistantAnswer.model_json_schema())
