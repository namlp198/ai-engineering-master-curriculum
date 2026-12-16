"""Đặc tả LAB-01-04. Sửa code của bạn, không sửa test."""

import importlib.util
from pathlib import Path

import numpy as np
from clean_pipeline import build_dataset
from sim_logs import FEATURES, generate
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score

spec = importlib.util.spec_from_file_location(
    "leaky_pipeline", Path(__file__).with_name("leaky_pipeline.py")
)
leaky = importlib.util.module_from_spec(spec)
spec.loader.exec_module(leaky)


def test_no_leaky_feature_and_temporal_split():
    data = generate(seed=2)
    X_train, _, X_test, _, info = build_dataset(data)
    assert "session_id" not in info["features"]
    assert set(info["features"]) <= set(FEATURES)
    assert data["timestamp"][info["train_idx"]].max() < data["timestamp"][info["test_idx"]].min()
    assert len(X_train) + len(X_test) == len(data["label"])


def test_scaler_is_fit_on_train_only():
    data = generate(seed=2)
    X_train, *_, info = build_dataset(data)
    raw = np.column_stack([data[n] for n in info["features"]])
    assert np.allclose(info["mean"], raw[info["train_idx"]].mean(axis=0))
    assert np.allclose(X_train.mean(axis=0), 0)


def test_leak_inflates_the_score():
    data = generate(seed=2)
    X_train, y_train, X_test, y_test, _ = build_dataset(data)
    model = LogisticRegression(max_iter=1000).fit(X_train, y_train)
    clean = average_precision_score(y_test, model.predict_proba(X_test)[:, 1])
    assert leaky.evaluate(data) > 0.99
    assert clean < 0.95
    assert clean > 3 * y_test.mean()  # vẫn hơn hẳn đoán ngẫu nhiên
