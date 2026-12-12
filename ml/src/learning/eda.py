"""Descriptive Wine exploration; never computes clinical metrics."""
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


def overview(features, target):
    return {
        "rows": len(features),
        "columns": len(features.columns),
        "feature_names": list(features.columns),
        "dtypes": features.dtypes.astype(str).to_dict(),
        "description": features.describe(),
        "missing": features.isna().sum(),
        "duplicate_rows": int(features.duplicated().sum()),
        "classes": target.value_counts().sort_index(),
    }


def histogram(features, column):
    fig, ax = plt.subplots()
    sns.histplot(data=features, x=column, bins=15, ax=ax)
    fig.tight_layout()
    return fig


def boxplot(features, target, column):
    fig, ax = plt.subplots()
    frame = pd.DataFrame({"feature": features[column], "class_zero": target})
    sns.boxplot(data=frame, x="class_zero", y="feature", ax=ax)
    ax.set_ylabel(column)
    fig.tight_layout()
    return fig


def correlation_heatmap(features):
    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(features.corr(), cmap="coolwarm", center=0, vmin=-1, vmax=1, ax=ax)
    fig.tight_layout()
    return fig