"""Smoke eval Tier 2: tỷ lệ đúng schema trước/sau repair và độ chính xác (LAB-03-04).

    python smoke_eval.py golden.jsonl --min-valid 0.995 --min-accuracy 0.7

Gọi model thật, tốn tiền. Cần WB_LOCAL_MODEL hoặc khóa Claude trong biến môi trường.
"""

import argparse
import asyncio
import json
import os
from collections.abc import Sequence
from pathlib import Path

from gateway import (
    AllProvidersFailed,
    AnthropicProvider,
    OpenAICompatProvider,
    Provider,
    ProviderError,
    Router,
)
from prompt_registry import Registry, as_data
from structured import OutputFailure, generate


async def evaluate(router: Router, system: str, items: Sequence[dict]) -> dict:
    valid_first = valid_final = correct = errors = 0
    for item in items:
        message = {"role": "user", "content": as_data("user_question", item["question"])}
        try:
            result = await generate(router, system, [message])
        except OutputFailure:
            continue
        except (AllProvidersFailed, ProviderError):
            errors += 1  # lỗi hạ tầng, không tính vào tỷ lệ schema
            continue
        valid_final += 1
        valid_first += not result.repaired
        answer = result.answer.answer.casefold()
        hit = any(e.casefold() in answer for e in item["expected"])
        correct += hit and not any(f.casefold() in answer for f in item.get("forbidden", []))
    n = len(items) - errors
    return {
        "items": len(items),
        "errors": errors,
        "valid_first": valid_first / n if n else 0.0,
        "valid_final": valid_final / n if n else 0.0,
        "accuracy": correct / n if n else 0.0,
    }


def passed(report: dict, min_valid: float, min_accuracy: float) -> bool:
    return (
        report["errors"] == 0
        and report["valid_final"] >= min_valid
        and report["accuracy"] >= min_accuracy
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke eval")
    parser.add_argument("golden")
    parser.add_argument("--min-valid", type=float, default=0.995)
    parser.add_argument("--min-accuracy", type=float, default=0.7)
    args = parser.parse_args()
    lines = Path(args.golden).read_text(encoding="utf-8").splitlines()
    items = [json.loads(line) for line in lines if line.strip()]
    local = os.environ.get("WB_LOCAL_MODEL")
    provider: Provider = (
        OpenAICompatProvider(local)
        if local
        else AnthropicProvider(
            api_key=os.environ.get("ANTHROPIC_API_KEY"),
            auth_token=os.environ.get("ANTHROPIC_AUTH_TOKEN"),
        )
    )
    prompt = Registry(Path(__file__).resolve().parents[1] / "prompts").get("assistant")
    router = Router(provider, total_timeout=180)
    report = asyncio.run(evaluate(router, prompt.text, items))
    print(json.dumps({"prompt_version": prompt.id, **report}, ensure_ascii=False, indent=2))
    return 0 if passed(report, args.min_valid, args.min_accuracy) else 1


if __name__ == "__main__":
    raise SystemExit(main())
