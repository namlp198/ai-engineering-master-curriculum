import csv
import json
import unicodedata

import pytest
from llm_client import Completion, LLMError, Price
from probe import (
    GoldenItem,
    build_models,
    grade,
    load_golden,
    percentile,
    run_probe,
    summarize,
    write_csv,
)

ITEM = GoldenItem("q1", "Thanh ghi nào bật clock GPIOA?", ["RCC_AHB1ENR"], ("TIM1",))


class FakeClient:
    def __init__(self, answers):
        self.answers = iter(answers)

    def complete(self, messages, temperature=None, max_tokens=0):
        answer = next(self.answers)
        if isinstance(answer, Exception):
            raise answer
        return Completion(answer, "fake", "stop", 100, 10, 0.5, 1.0, 1.5)


def test_grade():
    assert grade("Dùng  rcc_ahb1enr.", ITEM)
    assert not grade("RCC_AHB1ENR hoặc TIM1", ITEM)
    assert not grade("không biết", ITEM)


def test_grade_vietnamese_unicode_forms():
    item = GoldenItem("q", "?", [unicodedata.normalize("NFC", "điện áp")])
    assert grade(unicodedata.normalize("NFD", "Điện áp 3.3V"), item)


def test_percentile():
    assert percentile([], 50) is None
    assert percentile([3, 1, 2], 50) == 2
    assert percentile(list(range(1, 101)), 95) == 95


def test_variance_and_errors_are_reported():
    client = FakeClient(["RCC_AHB1ENR", "sai", LLMError("HTTP 529"), "RCC_AHB1ENR"])
    rows = run_probe({"a": client}, [ITEM], repeats=4, prices={"a": Price(1.0, 2.0)})
    (s,) = summarize(rows)
    assert (s["calls"], s["errors"], s["unstable_items"]) == (4, 1, 1)
    assert s["accuracy"] == pytest.approx(2 / 3)
    assert s["accuracy_std_runs"] > 0
    assert s["ttft_p50_s"] == 0.5
    assert s["usd_per_1000"] == pytest.approx(0.12)


def test_no_price_means_no_cost():
    (s,) = summarize(run_probe({"a": FakeClient(["x"])}, [ITEM], repeats=1))
    assert s["usd_per_1000"] is None


def test_load_golden_and_csv(tmp_path):
    golden = tmp_path / "g.jsonl"
    line = {"id": "q1", "question": "?", "expected": ["a"]}
    golden.write_text(json.dumps(line) + "\n\n", encoding="utf-8")
    items = load_golden(golden)
    out = tmp_path / "r.csv"
    write_csv(out, run_probe({"a": FakeClient(["a, có phẩy"])}, items, repeats=1))
    with out.open(encoding="utf-8", newline="") as f:
        assert next(csv.DictReader(f))["answer"] == "a, có phẩy"


def test_load_golden_rejects_bad_data(tmp_path):
    golden = tmp_path / "g.jsonl"
    line = json.dumps({"id": "q1", "question": "?", "expected": ["a"]})
    golden.write_text(f"{line}\n{line}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="trùng"):
        load_golden(golden)
    golden.write_text(json.dumps({"id": "q2", "question": "?", "expected": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="expected"):
        load_golden(golden)


def test_build_models_rejects_unknown_provider():
    with pytest.raises(ValueError):
        build_models([{"name": "x", "provider": "other", "model": "m"}])
