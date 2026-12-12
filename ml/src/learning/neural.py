"""Bounded, training-only nested CV of an educational Wine MLP."""
import json
import numpy as np
from sklearn.metrics import accuracy_score
from sklearn.model_selection import GridSearchCV, cross_val_score
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from .advanced import inner_cv, outer_cv, metrics, compare_all
from .dataset import load_binary_wine, split_wine


def mlp_search():
    pipeline = Pipeline([("scale", StandardScaler()),
                         ("mlp", MLPClassifier(solver="lbfgs", max_iter=800,
                                               alpha=0.01, random_state=42))])
    return GridSearchCV(pipeline, {"mlp__hidden_layer_sizes": [(8,), (16,), (16, 8)]},
                        cv=inner_cv(), scoring="accuracy", n_jobs=1, return_train_score=True)


def compare_with_mlp(x_train, y_train, x_test, y_test):
    fitted, report = compare_all(x_train, y_train, x_test, y_test)
    estimator = mlp_search()
    nested = cross_val_score(estimator, x_train, y_train, cv=outer_cv(), scoring="accuracy", n_jobs=1)
    estimator.fit(x_train, y_train)
    model = estimator.best_estimator_
    fitted["mlp"] = model
    report["mlp"] = {"training_accuracy": float(accuracy_score(y_train, model.predict(x_train))),
                     "search_cv": float(estimator.best_score_), "parameters": estimator.best_params_,
                     "nested_cv_mean": float(nested.mean()), "nested_cv_std": float(nested.std()),
                     "benchmark": metrics(model, x_test, y_test)}
    return fitted, report, estimator


def main():
    x, y = load_binary_wine()
    x_train, x_test, y_train, y_test = split_wine(x, y)
    _, report, search = compare_with_mlp(x_train, y_train, x_test, y_test)
    print(json.dumps({"models": report, "architecture_search": [
        {"params": p, "accuracy_mean": float(m), "accuracy_std": float(s)}
        for p, m, s in zip(search.cv_results_["params"], search.cv_results_["mean_test_score"], search.cv_results_["std_test_score"])
    ]}, indent=2))


if __name__ == "__main__":
    main()