"""Held-out evaluation for the Wine exercise."""
import json
import matplotlib.pyplot as plt
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix,
    f1_score, precision_score, recall_score, roc_auc_score, roc_curve, precision_recall_curve)
from .dataset import load_binary_wine, split_wine
from .train import train_models


def evaluate(model, features, target):
    pred = model.predict(features)
    prob = model.predict_proba(features)[:, 1]
    return {
        "accuracy": float(accuracy_score(target, pred)),
        "precision": float(precision_score(target, pred, zero_division=0)),
        "recall": float(recall_score(target, pred, zero_division=0)),
        "f1": float(f1_score(target, pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(target, prob)),
        "average_precision": float(average_precision_score(target, prob)),
        "confusion_matrix": confusion_matrix(target, pred, labels=[0, 1]).tolist(),
    }


def plot_curves(model, features, target):
    prob = model.predict_proba(features)[:, 1]
    fpr, tpr, _ = roc_curve(target, prob)
    precision, recall, _ = precision_recall_curve(target, prob)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].plot(fpr, tpr)
    axes[0].plot([0, 1], [0, 1], linestyle="--")
    axes[0].set(xlabel="False positive rate", ylabel="True positive rate", title="ROC curve")
    axes[1].plot(recall, precision)
    axes[1].set(xlabel="Recall", ylabel="Precision", title="Precision-recall curve")
    fig.tight_layout()
    return fig


def main():
    x, y = load_binary_wine()
    x_train, x_test, y_train, y_test = split_wine(x, y)
    models, cv = train_models(x_train, y_train)
    result = {"sizes": {"train": len(x_train), "test": len(x_test)}, "training_cv_means": cv,
              "held_out_test": {name: evaluate(model, x_test, y_test) for name, model in models.items()}}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()