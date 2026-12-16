"""Autograd tối giản trên số vô hướng và một MLP nhỏ."""

import math
import random


class Value:
    def __init__(self, data, parents=()):
        self.data = float(data)
        self.grad = 0.0
        self._parents = parents  # danh sách (nút cha, đạo hàm cục bộ)

    def __add__(self, other):
        other = _wrap(other)
        return Value(self.data + other.data, ((self, 1.0), (other, 1.0)))

    def __mul__(self, other):
        other = _wrap(other)
        return Value(self.data * other.data, ((self, other.data), (other, self.data)))

    def __pow__(self, k):
        return Value(self.data**k, ((self, k * self.data ** (k - 1)),))

    def __neg__(self):
        return self * -1

    def __sub__(self, other):
        return self + -_wrap(other)

    def __rsub__(self, other):
        return _wrap(other) - self

    def __truediv__(self, other):
        return self * _wrap(other) ** -1

    def __rtruediv__(self, other):
        return _wrap(other) / self

    __radd__ = __add__
    __rmul__ = __mul__

    def tanh(self):
        t = math.tanh(self.data)
        return Value(t, ((self, 1 - t * t),))

    def relu(self):
        return Value(max(0.0, self.data), ((self, float(self.data > 0)),))

    def exp(self):
        e = math.exp(self.data)
        return Value(e, ((self, e),))

    def log(self):
        return Value(math.log(self.data), ((self, 1 / self.data),))

    def backward(self):
        order, seen, stack = [], set(), [(self, False)]
        while stack:  # duyệt topo không đệ quy, đồ thị sâu không tràn stack
            node, expanded = stack.pop()
            if expanded:
                order.append(node)
            elif node not in seen:
                seen.add(node)
                stack.append((node, True))
                stack.extend((parent, False) for parent, _ in node._parents)
        self.grad = 1.0
        for node in reversed(order):
            for parent, local in node._parents:
                parent.grad += local * node.grad


def _wrap(x):
    return x if isinstance(x, Value) else Value(x)


class MLP:
    """Các tầng ẩn dùng tanh, tầng cuối tuyến tính."""

    def __init__(self, n_in, layers, seed=0):
        rng = random.Random(seed)
        sizes = [n_in, *layers]
        self.layers = [
            [([Value(rng.uniform(-1, 1)) for _ in range(i)], Value(0.0)) for _ in range(o)]
            for i, o in zip(sizes, sizes[1:], strict=False)
        ]

    def __call__(self, x):
        out = [_wrap(v) for v in x]
        for index, layer in enumerate(self.layers):
            out = [sum((w * v for w, v in zip(ws, out, strict=True)), b) for ws, b in layer]
            if index < len(self.layers) - 1:
                out = [v.tanh() for v in out]
        return out[0] if len(out) == 1 else out

    def parameters(self):
        return [p for layer in self.layers for ws, b in layer for p in (*ws, b)]
