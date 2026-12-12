"""Educational tree comparison on Wine; all searches use training data only."""
import json
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import accuracy_score, ConfusionMatrixDisplay, roc_curve, precision_recall_curve
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_validate, train_test_split
from sklearn.tree import DecisionTreeClassifier, plot_tree
from .dataset import load_binary_wine, split_wine
from .evaluate import evaluate
from .train import build_models


def cv_splitter():
    return StratifiedKFold(n_splits=5, shuffle=True, random_state=42)


def tree_searches(x_train, y_train):
    tree = GridSearchCV(DecisionTreeClassifier(random_state=42),
                        {"max_depth": [2, 3, None], "min_samples_leaf": [1, 3]},
                        scoring="accuracy", cv=cv_splitter(), n_jobs=1, return_train_score=True)
    forest = GridSearchCV(RandomForestClassifier(n_estimators=60, random_state=42, n_jobs=1, oob_score=True),
                          {"max_depth": [3, None], "min_samples_leaf": [1, 3]},
                          scoring="accuracy", cv=cv_splitter(), n_jobs=1, return_train_score=True)
    tree.fit(x_train, y_train)
    forest.fit(x_train, y_train)
    return tree, forest


def compare(x_train, y_train, x_test, y_test):
    tree, forest = tree_searches(x_train, y_train)
    models = build_models()
    models.update({"tree": tree.best_estimator_, "forest": forest.best_estimator_})
    rows = {}
    for name, model in models.items():
        scores = cross_validate(model, x_train, y_train, cv=cv_splitter(), scoring="accuracy", return_train_score=True)
        model.fit(x_train, y_train)
        rows[name] = {"training_accuracy": float(accuracy_score(y_train, model.predict(x_train))),
                      "cv_accuracy_mean": float(np.mean(scores["test_score"])),
                      "cv_accuracy_std": float(np.std(scores["test_score"])),
                      **evaluate(model, x_test, y_test)}
    return models, rows, tree, forest


def depth_comparison(x_train, y_train):
    result = {}
    for label, depth in (("unrestricted", None), ("depth_2", 2)):
        model = DecisionTreeClassifier(max_depth=depth, random_state=42)
        scores = cross_validate(model, x_train, y_train, cv=cv_splitter(), scoring="accuracy", return_train_score=True)
        result[label] = {"train_mean": float(np.mean(scores["train_score"])),
                         "validation_mean": float(np.mean(scores["test_score"])),
                         "validation_std": float(np.std(scores["test_score"]))}
    return result


def importance_validation(x_train, y_train):
    fit_x, val_x, fit_y, val_y = train_test_split(x_train, y_train, test_size=0.25, stratify=y_train, random_state=42)
    estimator = RandomForestClassifier(n_estimators=60, max_depth=3, random_state=42, n_jobs=1)
    estimator.fit(fit_x, fit_y)
    values = permutation_importance(estimator, val_x, val_y, scoring="accuracy", n_repeats=10, random_state=42, n_jobs=1)
    return pd.Series(values.importances_mean, index=x_train.columns).sort_values(ascending=False)


def draw_tree(model, feature_names):
    fig, ax = plt.subplots(figsize=(18, 9))
    plot_tree(model, feature_names=list(feature_names), class_names=["other", "class 0"], filled=True, max_depth=3, fontsize=7, ax=ax)
    fig.tight_layout()
    return fig


def comparison_plots(models, rows, x_test, y_test):
    fig, axes = plt.subplots(2, 2, figsize=(12, 9))
    labels = list(models)
    axes[0, 0].bar(labels, [rows[n]["cv_accuracy_mean"] for n in labels])
    axes[0, 0].set(title="Training CV accuracy", ylim=(0, 1.05))
    for name, model in models.items():
        prob = model.predict_proba(x_test)[:, 1]
        fpr, tpr, _ = roc_curve(y_test, prob)
        precision, recall, _ = precision_recall_curve(y_test, prob)
        axes[0, 1].plot(fpr, tpr, label=name)
        axes[1, 0].plot(recall, precision, label=name)
    axes[0, 1].set(title="Held-out ROC", xlabel="False positive rate", ylabel="True positive rate")
    axes[1, 0].set(title="Held-out precision-recall", xlabel="Recall", ylabel="Precision")
    axes[0, 1].legend(); axes[1, 0].legend()
    positions = np.arange(len(labels))
    axes[1, 1].bar(positions - .2, [rows[n]["training_accuracy"] for n in labels], width=.4, label="training")
    axes[1, 1].bar(positions + .2, [rows[n]["cv_accuracy_mean"] for n in labels], width=.4, label="CV validation")
    axes[1, 1].set_xticks(positions, labels)
    axes[1, 1].set(title="Training vs validation", ylim=(0, 1.05))
    axes[1, 1].legend()
    fig.tight_layout()
    matrices, axes = plt.subplots(1, len(labels), figsize=(14, 3))
    for ax, name in zip(axes, labels):
        ConfusionMatrixDisplay.from_predictions(y_test, models[name].predict(x_test), labels=[0, 1], ax=ax, colorbar=False)
        ax.set_title(name)
    matrices.tight_layout()
    return fig, matrices


def main():
    x, y = load_binary_wine()
    xt, xv, yt, yv = split_wine(x, y)
    models, rows, tree, forest = compare(xt, yt, xv, yv)
    result = {"models": rows, "tree_search": {"params": tree.best_params_, "best_cv": tree.best_score_},
              "forest_search": {"params": forest.best_params_, "best_cv": forest.best_score_},
              "tree_depth": depth_comparison(xt, yt),
              "forest_oob": float(forest.best_estimator_.oob_score_),
              "tree_importance": pd.Series(models["tree"].feature_importances_, index=x.columns).nlargest(5).to_dict(),
              "forest_importance": pd.Series(models["forest"].feature_importances_, index=x.columns).nlargest(5).to_dict(),
              "permutation_train_validation": importance_validation(xt, yt).head().to_dict()}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()