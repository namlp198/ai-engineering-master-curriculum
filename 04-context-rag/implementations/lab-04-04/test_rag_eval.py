import math
from pathlib import Path

import pytest
from documents import Meta, load_corpus, parse_markdown
from grounding import Answer
from rag_eval import (
    coverage_problems,
    evaluate_answers,
    evaluate_retrieval,
    load_ground_truth,
    retrieval_scores,
)
from retrieval import HashingEmbedder, Retriever

CORPUS = Path(__file__).resolve().parents[1] / "corpus"
CHUNKS = parse_markdown("# A\nx\n# B\ny\n# C\nz\n", Meta("d", "1"))
A, B, C = CHUNKS


def test_retrieval_metrics():
    s = retrieval_scores([C, A, B], ["d@1/A", "d@1/B"], k=2)
    assert s["recall"] == 0.5
    assert s["mrr"] == 0.5
    assert s["ndcg"] == pytest.approx((1 / math.log2(3)) / (1 + 1 / math.log2(3)))


def test_duplicate_hits_count_once():
    assert retrieval_scores([A, A], ["d@1/A", "d@1/B"])["recall"] == 0.5


def test_wrong_version_is_not_relevant():
    assert retrieval_scores([A], ["d@2/A"])["recall"] == 0.0


def test_sample_ground_truth_and_every_key_exists():
    pytest.importorskip("tree_sitter_c")
    items = load_ground_truth(CORPUS / "ground_truth.jsonl")
    chunks = load_corpus(CORPUS)
    for item in items:
        for key in item["relevant"]:
            assert (
                retrieval_scores(
                    [c for c in chunks if retrieval_scores([c], [key])["recall"]], [key]
                )["recall"]
                == 1.0
            ), key
    assert coverage_problems(items) == [f"mới có {len(items)}/60 câu"]


def test_loader_rejects_inconsistent_items(tmp_path):
    path = tmp_path / "g.jsonl"
    path.write_text('{"id":"1","kind":"numeric","relevant":[],"question":"q"}', encoding="utf-8")
    with pytest.raises(ValueError):
        load_ground_truth(path)


def test_evaluate_retrieval_on_corpus():
    pytest.importorskip("tree_sitter_c")
    items = load_ground_truth(CORPUS / "ground_truth.jsonl")
    report = evaluate_retrieval(Retriever(load_corpus(CORPUS), HashingEmbedder()), items)
    assert report["n"] == 7
    assert 0 <= report["recall"] <= 1 and report["p95_ms"] > 0


def test_answer_metrics():
    numeric = {"kind": "numeric", "expected": ["3.6 V"]}
    missing = {"kind": "unanswerable", "expected": []}
    report = evaluate_answers(
        [
            (numeric, Answer("answered", "Tối đa 3,6 V.")),
            (numeric, Answer("answered", "Tối đa 13.6 V.")),
            (missing, Answer("insufficient", "")),
            (missing, Answer("answered", "8 kênh")),
        ]
    )
    assert report == {"refusal_accuracy": 0.5, "numeric_accuracy": 0.5, "rejected": 0}
