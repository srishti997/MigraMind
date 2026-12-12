"""Wine learning models; no model or data is persisted."""
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def build_models():
    return {
        "baseline": DummyClassifier(strategy="prior"),
        "logistic": Pipeline([
            ("scale", StandardScaler()),
            ("classifier", LogisticRegression(max_iter=1000, random_state=42)),
        ]),
    }


def train_models(x_train, y_train):
    models = build_models()
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scores = {}
    for name, model in models.items():
        result = cross_validate(model, x_train, y_train, cv=cv, scoring=("accuracy", "f1", "roc_auc"))
        scores[name] = {metric: float(result["test_" + metric].mean()) for metric in ("accuracy", "f1", "roc_auc")}
        model.fit(x_train, y_train)
    return models, scores