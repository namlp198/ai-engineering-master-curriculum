"""Đặc tả LAB-01-03. Sửa code của bạn, không sửa test."""

import numpy as np
import pytest
from metrics import best_threshold, confusion, pr_auc, precision_recall_f1
from sim_logs import generate
from sklearn.metrics import average_precision_score, precision_recall_fscore_support


def test_confusion_and_scores():
    y, p = [1, 1, 1, 0, 0], [1, 0, 1, 1, 0]
    assert confusion(y, p) == (2, 1, 1, 1)
    expected = precision_recall_fscore_support(y, p, average="binary")[:3]
    assert precision_recall_f1(y, p) == pytest.approx(expected)


def test_accuracy_trap():
    y = generate(seed=1)["label"]
    nothing = np.zeros_like(y)
    assert (nothing == y).mean() > 0.95
    assert precision_recall_f1(y, nothing) == (0.0, 0.0, 0.0)


@pytest.mark.parametrize("decimals", [6, 1])  # decimals=1 tạo nhiều điểm trùng
def test_pr_auc_matches_sklearn(decimals):
    rng = np.random.default_rng(0)
    y = (rng.random(500) < 0.1).astype(int)
    score = np.round(rng.random(500) + 0.4 * y, decimals)
    assert pr_auc(y, score) == pytest.approx(average_precision_score(y, score))


def test_threshold_follows_costs():
    y = np.array([0, 0, 0, 1, 0, 1])
    score = np.array([0.1, 0.2, 0.3, 0.4, 0.6, 0.9])
    assert best_threshold(y, score, cost_fp=1, cost_fn=100) == pytest.approx(0.4)
    assert best_threshold(y, score, cost_fp=100, cost_fn=1) == pytest.approx(0.9)
