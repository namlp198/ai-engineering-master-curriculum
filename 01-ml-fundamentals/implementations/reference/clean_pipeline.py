"""Lời giải LAB-01-04: bỏ đặc trưng rò rỉ, tách theo thời gian, fit scaler trên train."""

import numpy as np
from sim_logs import FEATURES


def build_dataset(data, test_fraction=0.25):
    order = np.argsort(data["timestamp"], kind="stable")
    cut = int(len(order) * (1 - test_fraction))
    train_idx, test_idx = order[:cut], order[cut:]
    X = np.column_stack([data[n] for n in FEATURES])
    mean, std = X[train_idx].mean(axis=0), X[train_idx].std(axis=0)
    X = (X - mean) / np.where(std == 0, 1, std)
    y = data["label"]
    info = {"features": list(FEATURES), "train_idx": train_idx, "test_idx": test_idx, "mean": mean}
    return X[train_idx], y[train_idx], X[test_idx], y[test_idx], info
