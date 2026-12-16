"""Đặc tả LAB-01-02. Sửa code của bạn, không sửa test."""

import pytest
from autograd import MLP, Value


def expression(a, b, c):
    d = a * b + c**2
    e = (d.tanh() + a.relu() - b / c).exp()
    return (e + 1).log() * a + (2 - a) / (1 + b * b)


@pytest.mark.parametrize("point", [(0.5, -1.2, 2.0), (-0.7, 0.3, 1.5)])
def test_gradient_check(point):
    values = [Value(x) for x in point]
    expression(*values).backward()
    eps = 1e-6
    for i, v in enumerate(values):
        up = [Value(x + (eps if j == i else 0)) for j, x in enumerate(point)]
        down = [Value(x - (eps if j == i else 0)) for j, x in enumerate(point)]
        numeric = (expression(*up).data - expression(*down).data) / (2 * eps)
        assert v.grad == pytest.approx(numeric, abs=1e-5)


def test_reused_node_accumulates():
    a = Value(3.0)
    (a * a + a).backward()
    assert a.grad == pytest.approx(7.0)


def test_deep_graph_does_not_overflow():
    a = x = Value(1.0)
    for _ in range(5000):
        x = x + 1
    x.backward()
    assert a.grad == 1.0


def test_mlp_learns_xor():
    xs, ys = [(0, 0), (0, 1), (1, 0), (1, 1)], [-1, 1, 1, -1]
    model = MLP(2, [6, 1], seed=1)
    for _ in range(300):
        loss = sum((model(x) - y) ** 2 for x, y in zip(xs, ys, strict=True)) * 0.25
        for p in model.parameters():
            p.grad = 0.0
        loss.backward()
        for p in model.parameters():
            p.data -= 0.1 * p.grad
    assert loss.data < 0.05
