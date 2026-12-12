"""Small educational NumPy networks; binary targets and full-batch gradients."""
import numpy as np


def sigmoid(z):
    z = np.asarray(z, dtype=float)
    out = np.empty_like(z)
    pos = z >= 0
    out[pos] = 1 / (1 + np.exp(-z[pos]))
    ez = np.exp(z[~pos])
    out[~pos] = ez / (1 + ez)
    return out


def relu(z):
    return np.maximum(0, np.asarray(z, dtype=float))


def tanh(z):
    return np.tanh(np.asarray(z, dtype=float))


def binary_cross_entropy(logits, y):
    logits, y = np.asarray(logits, dtype=float), np.asarray(y, dtype=float)
    if logits.shape != y.shape or logits.size == 0 or not np.isin(y, [0, 1]).all():
        raise ValueError("logits and binary targets must have equal nonempty shapes")
    return float(np.mean(np.logaddexp(0, logits) - y * logits))


class Neuron:
    def __init__(self, inputs, seed=42):
        self.w = np.random.default_rng(seed).normal(0, 0.1, size=(inputs, 1))
        self.b = np.zeros((1, 1))

    def forward(self, x):
        return sigmoid(x @ self.w + self.b)

    def loss_gradients(self, x, y):
        z = x @ self.w + self.b
        delta = (sigmoid(z) - y) / len(x)
        return binary_cross_entropy(z, y), {"w": x.T @ delta, "b": delta.sum(axis=0, keepdims=True)}

    def train(self, x, y, epochs=1000, rate=0.1):
        losses = []
        for _ in range(epochs):
            loss, grads = self.loss_gradients(x, y)
            losses.append(loss)
            self.w -= rate * grads["w"]
            self.b -= rate * grads["b"]
        return losses


class TinyNetwork:
    def __init__(self, inputs=2, hidden=4, seed=42):
        rng = np.random.default_rng(seed)
        self.w1 = rng.normal(0, 0.7, (inputs, hidden))
        self.b1 = np.zeros((1, hidden))
        self.w2 = rng.normal(0, 0.7, (hidden, 1))
        self.b2 = np.zeros((1, 1))

    def forward(self, x):
        h = tanh(x @ self.w1 + self.b1)
        return sigmoid(h @ self.w2 + self.b2)

    def loss_gradients(self, x, y):
        h = tanh(x @ self.w1 + self.b1)
        z = h @ self.w2 + self.b2
        dz = (sigmoid(z) - y) / len(x)
        dh = (dz @ self.w2.T) * (1 - h * h)
        return binary_cross_entropy(z, y), {
            "w2": h.T @ dz, "b2": dz.sum(axis=0, keepdims=True),
            "w1": x.T @ dh, "b1": dh.sum(axis=0, keepdims=True)}

    def train(self, x, y, epochs=6000, rate=1.0):
        losses = []
        for _ in range(epochs):
            loss, grads = self.loss_gradients(x, y)
            losses.append(loss)
            for name, grad in grads.items():
                setattr(self, name, getattr(self, name) - rate * grad)
        return losses


def numerical_gradient_errors(model, x, y, epsilon=1e-6):
    _, analytical = model.loss_gradients(x, y)
    result = {}
    for name, expected in analytical.items():
        param = getattr(model, name)
        numerical = np.zeros_like(param)
        for index in np.ndindex(param.shape):
            original = param[index]
            try:
                param[index] = original + epsilon
                above = model.loss_gradients(x, y)[0]
                param[index] = original - epsilon
                below = model.loss_gradients(x, y)[0]
            finally:
                param[index] = original
            numerical[index] = (above - below) / (2 * epsilon)
        result[name] = float(np.max(np.abs(numerical - expected)))
    return result