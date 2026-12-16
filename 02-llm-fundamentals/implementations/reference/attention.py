"""Multi-head causal self-attention bằng NumPy (LAB-02-01)."""

import numpy as np


def softmax(x: np.ndarray) -> np.ndarray:
    shifted = x - x.max(axis=-1, keepdims=True)
    e = np.exp(shifted)
    return e / e.sum(axis=-1, keepdims=True)


def scaled_dot_product_attention(
    q: np.ndarray, k: np.ndarray, v: np.ndarray, causal: bool = False
) -> tuple[np.ndarray, np.ndarray]:
    """q: (..., Tq, d_k), k: (..., Tk, d_k), v: (..., Tk, d_v). Trả về (output, weights)."""
    scores = q @ np.swapaxes(k, -1, -2) / np.sqrt(q.shape[-1])
    if causal:
        t_q, t_k = scores.shape[-2:]
        future = np.triu(np.ones((t_q, t_k), dtype=bool), k=1)
        scores = np.where(future, -np.inf, scores)
    weights = softmax(scores)
    return weights @ v, weights


class MultiHeadAttention:
    def __init__(self, d_model: int, n_heads: int, seed: int = 0) -> None:
        if d_model % n_heads:
            raise ValueError("d_model phải chia hết cho n_heads")
        self.d_model = d_model
        self.n_heads = n_heads
        rng = np.random.default_rng(seed)
        scale = 1 / np.sqrt(d_model)
        self.w_q, self.w_k, self.w_v, self.w_o = (
            rng.normal(0.0, scale, (d_model, d_model)) for _ in range(4)
        )

    def _split(self, x: np.ndarray) -> np.ndarray:
        """(B, T, D) -> (B, H, T, D/H)."""
        b, t, _ = x.shape
        return x.reshape(b, t, self.n_heads, -1).transpose(0, 2, 1, 3)

    def forward(self, x: np.ndarray, causal: bool = True) -> np.ndarray:
        b, t, _ = x.shape
        q, k, v = (self._split(x @ w) for w in (self.w_q, self.w_k, self.w_v))
        out, _ = scaled_dot_product_attention(q, k, v, causal=causal)
        return out.transpose(0, 2, 1, 3).reshape(b, t, self.d_model) @ self.w_o
