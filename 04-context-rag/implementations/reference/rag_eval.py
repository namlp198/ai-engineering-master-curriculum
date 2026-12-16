"""Đánh giá tách tầng: retrieval và generation (LAB-04-04).

    python rag_eval.py <thư mục corpus> <ground_truth.jsonl> [--model TEN-MODEL-EMBEDDING]

Không có --model thì dùng HashingEmbedder: số đo chỉ để kiểm tra code, không để kết luận.
"""

import argparse
import io
import json
import math
import re
import sys
import time
from collections.abc import Sequence
from pathlib import Path

from documents import Chunk, load_corpus
from grounding import Answer
from retrieval import CONFIGS, HashingEmbedder, HttpEmbedder, Retriever

KINDS = ("numeric", "text", "multi", "unanswerable")
MINIMUM_SHARE = {"numeric": 0.25, "unanswerable": 0.15, "multi": 0.15}


def load_ground_truth(path: str | Path) -> list[dict]:
    items = [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    for item in items:
        if item["kind"] not in KINDS:
            raise ValueError(f"{item['id']}: kind không biết")
        if bool(item["relevant"]) == (item["kind"] == "unanswerable"):
            raise ValueError(f"{item['id']}: relevant không khớp kind")
    if len({i["id"] for i in items}) != len(items):
        raise ValueError("id trùng")
    return items


def coverage_problems(items: Sequence[dict], minimum_total: int = 60) -> list[str]:
    problems = []
    if len(items) < minimum_total:
        problems.append(f"mới có {len(items)}/{minimum_total} câu")
    for kind, share in MINIMUM_SHARE.items():
        actual = sum(i["kind"] == kind for i in items) / len(items) if items else 0.0
        if actual < share:
            problems.append(f"{kind}: {actual:.0%} < {share:.0%}")
    return problems


def key_of(chunk: Chunk, keys: Sequence[str]) -> str | None:
    """Đối chiếu theo doc@version/mục, không theo chunk id, để đổi cách chunk vẫn chấm được."""
    for key in keys:
        doc, _, section = key.partition("/")
        if f"{chunk.doc_id}@{chunk.version}" == doc and section in chunk.section:
            return key
    return None


def retrieval_scores(hits: Sequence[Chunk], relevant: Sequence[str], k: int = 5) -> dict:
    found: list[int] = []  # thứ hạng đầu tiên của mỗi nguồn đúng
    seen: set[str] = set()
    for rank, chunk in enumerate(hits[:k], start=1):
        key = key_of(chunk, relevant)
        if key and key not in seen:
            seen.add(key)
            found.append(rank)
    dcg = sum(1 / math.log2(r + 1) for r in found)
    ideal = sum(1 / math.log2(r + 1) for r in range(1, min(len(relevant), k) + 1))
    return {
        "recall": len(seen) / len(relevant),
        "mrr": 1 / found[0] if found else 0.0,
        "ndcg": dcg / ideal,
    }


def evaluate_retrieval(retriever: Retriever, items: Sequence[dict], k: int = 5) -> dict:
    scores, latencies = [], []
    for item in items:
        if not item["relevant"]:
            continue
        start = time.perf_counter()
        hits = retriever.search(item["question"], k)
        latencies.append(time.perf_counter() - start)
        scores.append(retrieval_scores(hits, item["relevant"], k))
    if not scores:
        raise ValueError("không có câu nào có nguồn đúng")
    out = {name: sum(s[name] for s in scores) / len(scores) for name in scores[0]}
    out["p95_ms"] = sorted(latencies)[math.ceil(0.95 * len(latencies)) - 1] * 1000
    out["n"] = len(scores)
    return out


def evaluate_answers(results: Sequence[tuple[dict, Answer]]) -> dict:
    """Faithfulness KHÔNG tính ở đây: theo gate M04 phải do người chấm."""
    unanswerable = [a for i, a in results if i["kind"] == "unanswerable"]
    numeric = [(i, a) for i, a in results if i["kind"] == "numeric"]

    def squash(text: str) -> str:
        return re.sub(r"\s+", "", re.sub(r"(?<=\d),(?=\d)", ".", text)).casefold()

    def exact(item: dict, a: Answer) -> bool:
        return a.status == "answered" and any(
            re.search(rf"(?<![\d.]){re.escape(squash(e))}", squash(a.text))
            for e in item["expected"]
        )

    def share(values: list[bool]) -> float | None:
        return sum(values) / len(values) if values else None

    return {
        "refusal_accuracy": share([a.status != "answered" for a in unanswerable]),
        "numeric_accuracy": share([exact(i, a) for i, a in numeric]),
        "rejected": sum(a.status == "rejected" for _, a in results),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="So cấu hình retrieval")
    parser.add_argument("corpus")
    parser.add_argument("ground_truth")
    parser.add_argument("--model", help="model embedding trên server kiểu OpenAI")
    parser.add_argument("-k", type=int, default=5)
    args = parser.parse_args()
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")  # console Windows mặc định là cp1252
    chunks = load_corpus(args.corpus)
    items = load_ground_truth(args.ground_truth)
    embedder = HttpEmbedder(args.model) if args.model else HashingEmbedder()
    report = {
        "embedder": args.model or "hashing (chỉ để thử code)",
        "coverage": coverage_problems(items),
        "configs": {
            name: evaluate_retrieval(Retriever(chunks, embedder, name), items, args.k)
            for name in CONFIGS
            if name != "hybrid_rerank"
        },
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
