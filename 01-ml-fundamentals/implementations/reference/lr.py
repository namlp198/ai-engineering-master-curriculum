"""Logistic regression tự cài bằng NumPy, có L2 (không phạt bias)."""

import numpy as np


def sigmoid(z):
    return np.exp(-np.logaddexp(0, -z))


def loss_and_grad(w, b, X, y, l2=0.0):
    """Trả (loss, dw, db). Loss = BCE trung bình + l2/2 * ||w||^2."""
    z = X @ w + b
    loss = np.mean(np.logaddexp(0, z) - y * z) + 0.5 * l2 * w @ w
    error = sigmoid(z) - y
    return loss, X.T @ error / len(y) + l2 * w, error.mean()


class LogisticRegression:
    def __init__(self, lr=0.1, epochs=3000, l2=0.0):
        self.lr, self.epochs, self.l2 = lr, epochs, l2
        self.w, self.b, self.history = None, 0.0, []

    def fit(self, X, y):
        self.w, self.b, self.history = np.zeros(X.shape[1]), 0.0, []
        for _ in range(self.epochs):
            loss, dw, db = loss_and_grad(self.w, self.b, X, y, self.l2)
            self.w -= self.lr * dw
            self.b -= self.lr * db
            self.history.append(loss)
        return self

    def predict_proba(self, X):
        return sigmoid(X @ self.w + self.b)

    def predict(self, X, threshold=0.5):
        return (self.predict_proba(X) >= threshold).astype(int)
