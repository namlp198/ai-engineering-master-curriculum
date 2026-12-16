"""Đặc tả LAB-01-01. Sửa code của bạn, không sửa test."""

import numpy as np
from lr import LogisticRegression, loss_and_grad
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression as SkLogisticRegression
from sklearn.metrics import log_loss


def data():
    X, y = make_classification(n_samples=600, n_features=6, n_informative=4, random_state=3)
    X = (X - X.mean(axis=0)) / X.std(axis=0)
    return X, y


def test_gradient_matches_numerical():
    X, y = data()
    w, b, eps = np.linspace(-1, 1, X.shape[1]), 0.3, 1e-6
    _, dw, db = loss_and_grad(w, b, X, y, l2=0.1)
    for i in range(len(w)):
        step = np.eye(len(w))[i] * eps
        up = loss_and_grad(w + step, b, X, y, 0.1)[0]
        down = loss_and_grad(w - step, b, X, y, 0.1)[0]
        assert abs((up - down) / (2 * eps) - dw[i]) < 1e-6
    up, down = loss_and_grad(w, b + eps, X, y, 0.1)[0], loss_and_grad(w, b - eps, X, y, 0.1)[0]
    assert abs((up - down) / (2 * eps) - db) < 1e-6


def test_loss_is_stable_for_large_inputs():
    loss, dw, _ = loss_and_grad(
        np.array([1000.0]), 0.0, np.array([[1.0], [-1.0]]), np.array([0, 1])
    )
    assert np.isfinite(loss) and np.isfinite(dw).all()


def test_matches_sklearn():
    X, y = data()
    l2 = 0.01
    ours = LogisticRegression(lr=0.5, epochs=3000, l2=l2).fit(X, y)
    ref = SkLogisticRegression(C=1 / (l2 * len(y)), tol=1e-8, max_iter=1000).fit(X, y)
    assert abs((ours.predict(X) == y).mean() - ref.score(X, y)) <= 0.01
    assert abs(log_loss(y, ours.predict_proba(X)) - log_loss(y, ref.predict_proba(X))) <= 0.005
    assert np.allclose(ours.w, ref.coef_[0], atol=0.02)
    assert ours.history[-1] < ours.history[0]
