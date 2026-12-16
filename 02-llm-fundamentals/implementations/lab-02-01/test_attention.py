import numpy as np
import pytest
from attention import MultiHeadAttention, scaled_dot_product_attention


def rng_array(*shape, seed=0):
    return np.random.default_rng(seed).normal(size=shape)


def test_weights_are_distributions():
    q, k, v = (rng_array(2, 5, 8, seed=s) for s in range(3))
    out, w = scaled_dot_product_attention(q, k, v)
    assert out.shape == (2, 5, 8)
    np.testing.assert_allclose(w.sum(-1), 1.0)


def test_causal_weights_ignore_future():
    q, k, v = (rng_array(1, 6, 4, seed=s) for s in range(3))
    _, w = scaled_dot_product_attention(q, k, v, causal=True)
    assert np.all(np.triu(w[0], k=1) == 0)


def test_large_scores_stay_finite():
    q = np.full((1, 3, 4), 1e3)
    out, _ = scaled_dot_product_attention(q, q, q, causal=True)
    assert np.isfinite(out).all()


@pytest.mark.parametrize("cut", [1, 3, 6])
def test_no_leak_from_future_tokens(cut):
    mha = MultiHeadAttention(d_model=16, n_heads=4, seed=1)
    x = rng_array(2, 8, 16)
    changed = x.copy()
    changed[:, cut:] += rng_array(2, 8 - cut, 16, seed=9)
    a, b = mha.forward(x), mha.forward(changed)
    np.testing.assert_allclose(a[:, :cut], b[:, :cut], atol=1e-12)
    assert not np.allclose(a[:, cut:], b[:, cut:])


def test_d_model_must_divide_heads():
    with pytest.raises(ValueError):
        MultiHeadAttention(d_model=10, n_heads=4)


@pytest.mark.parametrize("causal", [False, True])
def test_matches_torch_function(causal):
    torch = pytest.importorskip("torch")
    q, k, v = (rng_array(2, 4, 7, 8, seed=s) for s in range(3))
    ours, _ = scaled_dot_product_attention(q, k, v, causal=causal)
    theirs = torch.nn.functional.scaled_dot_product_attention(
        torch.from_numpy(q), torch.from_numpy(k), torch.from_numpy(v), is_causal=causal
    )
    np.testing.assert_allclose(ours, theirs.numpy(), rtol=0, atol=1e-5)


def test_matches_torch_multihead():
    torch = pytest.importorskip("torch")
    mha = MultiHeadAttention(d_model=24, n_heads=6, seed=3)
    x = rng_array(2, 9, 24)
    tx = torch.from_numpy(x)

    def heads(w):
        return (tx @ torch.from_numpy(w)).view(2, 9, 6, 4).transpose(1, 2)

    out = torch.nn.functional.scaled_dot_product_attention(
        heads(mha.w_q), heads(mha.w_k), heads(mha.w_v), is_causal=True
    )
    theirs = out.transpose(1, 2).reshape(2, 9, 24) @ torch.from_numpy(mha.w_o)
    np.testing.assert_allclose(mha.forward(x), theirs.numpy(), rtol=0, atol=1e-5)
