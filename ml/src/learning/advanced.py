"""Nested-CV Wine educational comparison; test split is a reused benchmark."""
import json
import matplotlib.pyplot as plt
import numpy as np
from sklearn.base import clone
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score, confusion_matrix, roc_curve, precision_recall_curve)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from .dataset import load_binary_wine, split_wine
from .train import build_models


def search_specs():
    return {
        "tree": (DecisionTreeClassifier(random_state=42), {"max_depth": [2, 3, None], "min_samples_leaf": [1, 3]}),
        "forest": (RandomForestClassifier(n_estimators=60, random_state=42, n_jobs=1), {"max_depth": [3, None], "min_samples_leaf": [1, 3]}),
        "boosting": (GradientBoostingClassifier(random_state=42), {"learning_rate": [0.05, 0.1], "n_estimators": [40, 80], "max_depth": [1, 2]}),
        "svm": (Pipeline([("scale", StandardScaler()), ("svc", SVC())]),
                [{"svc__kernel": ["linear"], "svc__C": [0.1, 1]},
                 {"svc__kernel": ["rbf"], "svc__C": [0.1, 1], "svc__gamma": ["scale", 0.1]}]),
    }


def inner_cv():
    return StratifiedKFold(n_splits=3, shuffle=True, random_state=42)


def outer_cv():
    return StratifiedKFold(n_splits=3, shuffle=True, random_state=99)


def make_search(name):
    model, grid = search_specs()[name]
    return GridSearchCV(model, grid, cv=inner_cv(), scoring="accuracy", n_jobs=1)


def score_values(model, x):
    if hasattr(model, "decision_function"):
        return model.decision_function(x)
    return model.predict_proba(x)[:, 1]


def metrics(model, x, y):
    pred, score = model.predict(x), score_values(model, x)
    return {"accuracy": float(accuracy_score(y, pred)), "precision": float(precision_score(y, pred, zero_division=0)),
            "recall": float(recall_score(y, pred, zero_division=0)), "f1": float(f1_score(y, pred, zero_division=0)),
            "roc_auc": float(roc_auc_score(y, score)), "average_precision": float(average_precision_score(y, score)),
            "confusion_matrix": confusion_matrix(y, pred, labels=[0, 1]).tolist()}


def compare_all(x_train, y_train, x_test, y_test):
    fitted, report = {}, {}
    baseline = build_models()
    for name in ("baseline", "logistic", "tree", "forest", "boosting", "svm"):
        estimator = baseline[name] if name in baseline else make_search(name)
        nested = cross_val_score(estimator, x_train, y_train, cv=outer_cv(), scoring="accuracy", n_jobs=1)
        estimator.fit(x_train, y_train)
        model = estimator.best_estimator_ if isinstance(estimator, GridSearchCV) else estimator
        fitted[name] = model
        report[name] = {"training_accuracy": float(accuracy_score(y_train, model.predict(x_train))),
                        "search_cv": float(estimator.best_score_) if isinstance(estimator, GridSearchCV) else None,
                        "parameters": estimator.best_params_ if isinstance(estimator, GridSearchCV) else None,
                        "nested_cv_mean": float(nested.mean()), "nested_cv_std": float(nested.std()),
                        "benchmark": metrics(model, x_test, y_test)}
    return fitted, report


def staged_boosting(x_train, y_train):
    a, b, ya, yb = train_test_split(x_train, y_train, test_size=0.25, stratify=y_train, random_state=42)
    result = {}
    for rate in (0.05, 0.1):
        model = GradientBoostingClassifier(learning_rate=rate, n_estimators=80, max_depth=1, random_state=42)
        model.fit(a, ya)
        result[rate] = {"training": [float(accuracy_score(ya, p)) for p in model.staged_predict(a)],
                        "validation": [float(accuracy_score(yb, p)) for p in model.staged_predict(b)]}
    return result


def comparison_figures(models, report, x_test, y_test):
    fig, ax = plt.subplots(1, 3, figsize=(15, 4))
    names = list(models)
    ax[0].bar(names, [report[n]["nested_cv_mean"] for n in names],
              yerr=[report[n]["nested_cv_std"] for n in names])
    ax[0].set(title="Training nested CV", ylim=(0, 1.05))
    ax[0].tick_params(axis="x", rotation=40)
    for name, model in models.items():
        scores = score_values(model, x_test)
        fpr, tpr, _ = roc_curve(y_test, scores)
        precision, recall, _ = precision_recall_curve(y_test, scores)
        ax[1].plot(fpr, tpr, label=name)
        ax[2].plot(recall, precision, label=name)
    ax[1].set(title="Previously viewed benchmark ROC", xlabel="FPR", ylabel="TPR")
    ax[2].set(title="Benchmark precision-recall", xlabel="Recall", ylabel="Precision")
    ax[1].legend(fontsize=7); ax[2].legend(fontsize=7)
    fig.tight_layout()
    return fig


def main():
    x, y = load_binary_wine()
    xt, xv, yt, yv = split_wine(x, y)
    _, report = compare_all(xt, yt, xv, yv)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()