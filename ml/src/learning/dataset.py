"""Load the Wine dataset bundled with scikit-learn; no download."""
from sklearn.datasets import load_wine
from sklearn.model_selection import train_test_split


def load_binary_wine():
    bunch = load_wine(as_frame=True)
    features = bunch.data.copy()
    target = (bunch.target == 0).astype(int).rename("class_zero")
    return features, target


def split_wine(features, target, *, seed=42):
    return train_test_split(features, target, test_size=0.20, random_state=seed, stratify=target)