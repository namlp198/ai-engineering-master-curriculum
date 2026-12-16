"""Chạy Golden Set trên nhiều model và tổng hợp chỉ số (LAB-02-03).

python probe.py golden.jsonl models.json --repeats 5 --out results.csv
"""

import argparse
import csv
import io
import json
import math
import os
import statistics
import sys
import unicodedata
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

from llm_client import AnthropicClient, LLMError, OpenAICompatClient, Price, cost_usd


@dataclass(frozen=True)
class GoldenItem:
    id: str
    question: str
    expected: list[str]  # chỉ cần khớp một
    forbidden: tuple[str, ...] = ()  # khớp bất kỳ là sai


@dataclass
class Row:
    model: str
    temperature: float | None
    item: str
    run: int
    correct: bool | None  # None nếu lời gọi lỗi
    answer: str = ""
    stop_reason: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    ttft_s: float | None = None
    tps: float | None = None
    total_s: float | None = None
    cost_usd: float | None = None
    error: str = ""


def load_golden(path: str | Path) -> list[GoldenItem]:
    items = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        if not raw.get("expected"):
            raise ValueError(f"{raw.get('id')}: thiếu expected")
        items.append(
            GoldenItem(raw["id"], raw["question"], raw["expected"], tuple(raw.get("forbidden", ())))
        )
    if len({i.id for i in items}) != len(items):
        raise ValueError("id trong golden set bị trùng")
    return items


def normalize(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def grade(answer: str, item: GoldenItem) -> bool:
    """Chấm bằng khớp chuỗi con: rẻ và lặp lại được, nhưng phải đọc lại các câu trượt."""
    a = normalize(answer)
    if any(normalize(f) in a for f in item.forbidden):
        return False
    return any(normalize(e) in a for e in item.expected)


def run_probe(
    models: dict,
    items: Sequence[GoldenItem],
    repeats: int = 5,
    temperatures: Sequence[float | None] = (None,),
    prices: dict[str, Price] | None = None,
    max_tokens: int = 2048,
) -> list[Row]:
    rows = []
    for name, client in models.items():
        for temperature in temperatures:
            for run in range(repeats):
                for item in items:
                    rows.append(
                        _one(name, client, item, run, temperature, prices or {}, max_tokens)
                    )
    return rows


def _one(name, client, item, run, temperature, prices, max_tokens) -> Row:
    try:
        c = client.complete(
            [{"role": "user", "content": item.question}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
    except (LLMError, ValueError) as exc:
        return Row(name, temperature, item.id, run, None, error=str(exc))
    return Row(
        name,
        temperature,
        item.id,
        run,
        grade(c.text, item),
        c.text,
        c.stop_reason,
        c.input_tokens,
        c.output_tokens,
        c.ttft_s,
        c.tps,
        c.total_s,
        cost_usd(c, prices[name]) if name in prices else None,
    )


def percentile(values: Sequence[float], q: float) -> float | None:
    """Nearest-rank: luôn trả về một giá trị đã đo."""
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(math.ceil(q / 100 * len(ordered)), 1) - 1]


def _mean(values: list) -> float | None:
    present = [v for v in values if v is not None]
    return statistics.fmean(present) if present else None


def summarize(rows: Sequence[Row]) -> list[dict]:
    groups: dict[tuple, list[Row]] = {}
    for r in rows:
        groups.setdefault((r.model, r.temperature), []).append(r)
    out = []
    for (model, temperature), group in groups.items():
        ok = [r for r in group if r.correct is not None]
        by_run: dict[int, list[bool]] = {}
        by_item: dict[str, set[bool]] = {}
        for r in ok:
            by_run.setdefault(r.run, []).append(bool(r.correct))
            by_item.setdefault(r.item, set()).add(bool(r.correct))
        run_acc = [statistics.fmean(v) for v in by_run.values()]
        ttft = [r.ttft_s for r in ok if r.ttft_s is not None]
        cost = _mean([r.cost_usd for r in ok])
        out.append(
            {
                "model": model,
                "temperature": temperature,
                "calls": len(group),
                "errors": len(group) - len(ok),
                "accuracy": _mean([float(bool(r.correct)) for r in ok]),
                "accuracy_std_runs": statistics.pstdev(run_acc) if run_acc else None,
                "unstable_items": sum(len(v) > 1 for v in by_item.values()),
                "ttft_p50_s": percentile(ttft, 50),
                "ttft_p95_s": percentile(ttft, 95),
                "tps_mean": _mean([r.tps for r in ok]),
                "usd_per_1000": None if cost is None else cost * 1000,
            }
        )
    return out


def write_csv(path: str | Path, rows: Sequence[Row]) -> None:
    if not rows:
        raise ValueError("không có dòng nào để ghi")
    with Path(path).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(asdict(rows[0])))
        writer.writeheader()
        writer.writerows(asdict(r) for r in rows)


def build_models(config: list[dict]) -> tuple[dict, dict[str, Price]]:
    """Khóa bí mật chỉ đọc từ biến môi trường, không nằm trong file cấu hình."""
    models, prices = {}, {}
    for entry in config:
        name, provider = entry["name"], entry["provider"]
        if provider == "anthropic":
            models[name] = AnthropicClient(
                entry["model"],
                api_key=os.environ.get("ANTHROPIC_API_KEY"),
                auth_token=os.environ.get("ANTHROPIC_AUTH_TOKEN"),
                effort=entry.get("effort"),
            )
        elif provider == "openai-compatible":
            kwargs = {k: entry[k] for k in ("base_url", "max_tokens_field") if k in entry}
            key_env = entry.get("api_key_env")
            models[name] = OpenAICompatClient(
                entry["model"], api_key=os.environ[key_env] if key_env else None, **kwargs
            )
        else:
            raise ValueError(f"provider không hỗ trợ: {provider}")
        if "price" in entry:
            prices[name] = Price(**entry["price"])
    return models, prices


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Chạy Golden Set trên nhiều model")
    parser.add_argument("golden")
    parser.add_argument("models")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--temperature", type=float, action="append")
    parser.add_argument("--max-tokens", type=int, default=2048)
    parser.add_argument("--out", default="results.csv")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")  # console Windows mặc định là cp1252

    items = load_golden(args.golden)
    config = json.loads(Path(args.models).read_text(encoding="utf-8"))
    models, prices = build_models(config)
    temperatures = args.temperature or [None]
    calls = len(models) * len(temperatures) * args.repeats * len(items)
    print(f"{calls} lời gọi", file=sys.stderr)
    rows = run_probe(models, items, args.repeats, temperatures, prices, args.max_tokens)
    write_csv(args.out, rows)
    print(json.dumps(summarize(rows), ensure_ascii=False, indent=2))
    return 0 if any(r.correct is not None for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
