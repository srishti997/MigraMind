import sys
from pathlib import Path

import numpy as np
from sklearn.model_selection import GridSearchCV, cross_val_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.learning.neuron import Neuron, TinyNetwork, binary_cross_entropy, numerical_gradient_errors, relu, sigmoid, tanh
from src.learning.dataset import load_binary_wine, split_wine
from src.learning.advanced import outer_cv
from src.learning.neural import mlp_search


def test_activations_and_stable_loss():
    np.testing.assert_allclose(sigmoid(np.array([-1000., 0., 1000.])), [0, .5, 1])
    np.testing.assert_allclose(relu([-1, 0, 2]), [0, 0, 2])
    np.testing.assert_allclose(tanh([0]), [0])
    assert np.isfinite(binary_cross_entropy(np.array([[-1000.], [1000.]]), np.array([[1.], [0.]])))
    np.testing.assert_allclose(binary_cross_entropy(np.array([[0.]]), np.array([[1.]])), np.log(2))


def test_neuron_gradients_and_loss_reduction():
    x = np.array([[0., 0.], [0., 1.], [1., 0.], [1., 1.]])
    y = np.array([[0.], [1.], [1.], [1.]])
    model = Neuron(2)
    assert model.forward(x).shape == (4, 1)
    assert max(numerical_gradient_errors(model, x, y).values()) < 1e-7
    losses = model.train(x, y)
    assert losses[-1] < losses[0]


def test_network_gradients_and_xor():
    x = np.array([[0., 0.], [0., 1.], [1., 0.], [1., 1.]])
    y = np.array([[0.], [1.], [1.], [0.]])
    model = TinyNetwork()
    assert model.forward(x).shape == (4, 1)
    assert max(numerical_gradient_errors(model, x, y).values()) < 1e-7
    losses = model.train(x, y)
    assert losses[-1] < losses[0]
    np.testing.assert_array_equal((model.forward(x) >= .5).astype(int), y)


def test_mlp_determinism_probabilities_and_training_scaler():
    x, y = load_binary_wine()
    train, test, yt, _ = split_wine(x, y)
    first, second = mlp_search(), mlp_search()
    first.fit(train, yt); second.fit(train, yt)
    assert first.best_params_ == second.best_params_
    np.testing.assert_allclose(first.predict_proba(test), second.predict_proba(test))
    probs = first.predict_proba(test)
    assert probs.shape == (len(test), 2) and np.all((probs >= 0) & (probs <= 1))
    np.testing.assert_allclose(probs.sum(axis=1), 1)
    np.testing.assert_allclose(first.best_estimator_.named_steps["scale"].mean_, train.mean().to_numpy())


def test_nested_search_never_sees_benchmark(monkeypatch):
    x, y = load_binary_wine()
    train, test, yt, _ = split_wine(x, y)
    seen = []
    original = GridSearchCV.fit
    def checked(self, features, target, **kwargs):
        assert set(features.index).isdisjoint(set(test.index))
        seen.append(len(features))
        return original(self, features, target, **kwargs)
    monkeypatch.setattr(GridSearchCV, "fit", checked)
    result = cross_val_score(mlp_search(), train, yt, cv=outer_cv())
    assert len(result) == 3 and len(seen) == 3 and all(n < len(train) for n in seen)