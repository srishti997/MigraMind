import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, average_precision_score
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.learning.dataset import load_binary_wine, split_wine
from src.learning.eda import overview
from src.learning.train import train_models
from src.learning.evaluate import evaluate


def test_load_and_mapping():
    x, y = load_binary_wine()
    assert x.shape == (178, 13)
    assert y.value_counts().to_dict() == {0: 119, 1: 59}
    assert overview(x, y)["missing"].sum() == 0


def test_split_is_reproducible_stratified_and_disjoint():
    x, y = load_binary_wine()
    a, b, c, d = split_wine(x, y)
    a2, b2, _, _ = split_wine(x, y)
    assert a.index.tolist() == a2.index.tolist() and b.index.tolist() == b2.index.tolist()
    assert set(a.index).isdisjoint(set(b.index))
    assert len(a) == 142 and len(b) == 36
    assert abs(c.mean() - d.mean()) < 0.03


def test_preprocessing_fits_only_train_and_models_predict():
    x, y = load_binary_wine()
    train, test, yt, ye = split_wine(x, y)
    models, cv = train_models(train, yt)
    scaler = models["logistic"].named_steps["scale"]
    np.testing.assert_allclose(scaler.mean_, train.mean().to_numpy())
    assert set(cv) == {"baseline", "logistic"}
    assert len(models["logistic"].predict(test)) == len(ye)
    assert np.all((models["logistic"].predict_proba(test)[:, 1] >= 0) & (models["logistic"].predict_proba(test)[:, 1] <= 1))


def test_evaluation_metrics_match_sklearn():
    x, y = load_binary_wine()
    train, test, yt, ye = split_wine(x, y)
    models, _ = train_models(train, yt)
    model = models["logistic"]
    result = evaluate(model, test, ye)
    assert result["accuracy"] == accuracy_score(ye, model.predict(test))
    assert result["average_precision"] == average_precision_score(ye, model.predict_proba(test)[:, 1])
    assert sum(map(sum, result["confusion_matrix"])) == len(ye)

def test_tree_search_training_only_and_deterministic(monkeypatch):
    from sklearn.model_selection import GridSearchCV
    from src.learning.trees import tree_searches
    x, y = load_binary_wine()
    train, test, yt, _ = split_wine(x, y)
    seen = []
    original = GridSearchCV.fit

    def checked(self, features, target, **kwargs):
        seen.append(set(features.index))
        assert set(features.index).isdisjoint(set(test.index))
        return original(self, features, target, **kwargs)

    monkeypatch.setattr(GridSearchCV, "fit", checked)
    a, b = tree_searches(train, yt)
    a2, b2 = tree_searches(train, yt)
    assert len(seen) == 4
    assert a.best_params_ == a2.best_params_ and b.best_params_ == b2.best_params_
    np.testing.assert_array_equal(a.predict(test), a2.predict(test))
    np.testing.assert_array_equal(b.predict(test), b2.predict(test))


def test_tree_models_predictions_importance_and_evaluation():
    from src.learning.trees import tree_searches, importance_validation
    x, y = load_binary_wine()
    train, test, yt, ye = split_wine(x, y)
    for search in tree_searches(train, yt):
        model = search.best_estimator_
        assert model.predict(test).shape == (len(test),)
        probabilities = model.predict_proba(test)
        np.testing.assert_allclose(probabilities.sum(axis=1), 1)
        assert probabilities.shape == (len(test), 2)
        assert len(model.feature_importances_) == x.shape[1]
        assert evaluate(model, test, ye)["accuracy"] == accuracy_score(ye, model.predict(test))
    assert len(importance_validation(train, yt)) == x.shape[1]

def test_advanced_grids_and_training_fold_separation(monkeypatch):
    from sklearn.model_selection import GridSearchCV, cross_val_score
    from src.learning.advanced import make_search, outer_cv, search_specs
    x, y = load_binary_wine()
    train, test, yt, _ = split_wine(x, y)
    grids = search_specs()["svm"][1]
    assert all("svc__gamma" not in grid for grid in grids if grid["svc__kernel"] == ["linear"])
    seen = []
    original = GridSearchCV.fit

    def checked(self, features, target, **kwargs):
        assert set(features.index).isdisjoint(set(test.index))
        seen.append(len(features))
        return original(self, features, target, **kwargs)

    monkeypatch.setattr(GridSearchCV, "fit", checked)
    scores = cross_val_score(make_search("svm"), train, yt, cv=outer_cv(), scoring="accuracy")
    assert len(scores) == 3 and len(seen) == 3 and all(n < len(train) for n in seen)


def test_advanced_deterministic_scores_and_scaling():
    from src.learning.advanced import make_search, metrics, score_values
    x, y = load_binary_wine()
    train, test, yt, ye = split_wine(x, y)
    for name in ("boosting", "svm"):
        first, second = make_search(name), make_search(name)
        first.fit(train, yt)
        second.fit(train, yt)
        assert first.best_params_ == second.best_params_
        np.testing.assert_array_equal(first.predict(test), second.predict(test))
        assert score_values(first.best_estimator_, test).shape == (len(test),)
        assert metrics(first.best_estimator_, test, ye)["accuracy"] == accuracy_score(ye, first.predict(test))
        if name == "boosting":
            assert first.predict_proba(test).shape == (len(test), 2)
            np.testing.assert_allclose(first.predict_proba(test).sum(axis=1), 1)
        else:
            np.testing.assert_allclose(first.best_estimator_.named_steps["scale"].mean_, train.mean().to_numpy())
            assert not hasattr(first.best_estimator_, "predict_proba")