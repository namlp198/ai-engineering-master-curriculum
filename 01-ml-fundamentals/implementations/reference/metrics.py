"""Metric phân loại nhị phân tự cài."""

import numpy as np


def confusion(y_true, y_pred):
    """Trả (tp, fp, fn, tn)."""
    t, p = np.asarray(y_true).astype(bool), np.asarray(y_pred).astype(bool)
    return tuple(int(m.sum()) for m in (t & p, ~t & p, t & ~p, ~t & ~p))


def precision_recall_f1(y_true, y_pred):
    tp, fp, fn, _ = confusion(y_true, y_pred)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    total = precision + recall
    return precision, recall, 2 * precision * recall / total if total else 0.0


def pr_auc(y_true, score):
    """Average precision; các mẫu cùng điểm số được tính như một ngưỡng."""
    y_true, score = np.asarray(y_true), np.asarray(score)
    order = np.argsort(-score, kind="stable")
    y, s = y_true[order], score[order]
    ends = np.r_[np.nonzero(np.diff(s))[0], len(s) - 1]
    tp = np.cumsum(y)[ends]
    precision = tp / (ends + 1)
    recall = tp / y.sum()
    return float(np.sum(np.diff(np.r_[0.0, recall]) * precision))


def best_threshold(y_true, score, cost_fp, cost_fn):
    """Ngưỡng có tổng chi phí nhỏ nhất (dự đoán 1 khi score >= ngưỡng)."""
    candidates = np.r_[np.unique(score), np.inf]
    costs = []
    for threshold in candidates:
        _, fp, fn, _ = confusion(y_true, np.asarray(score) >= threshold)
        costs.append(cost_fp * fp + cost_fn * fn)
    return float(candidates[int(np.argmin(costs))])
