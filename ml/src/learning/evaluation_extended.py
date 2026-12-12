"""Training-derived calibration, thresholds and explanations for Wine."""
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance, PartialDependenceDisplay
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, brier_score_loss,
    confusion_matrix, f1_score, log_loss, matthews_corrcoef, roc_auc_score, average_precision_score)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from .dataset import load_binary_wine, split_wine


def folds(seed=42):
    return StratifiedKFold(n_splits=3, shuffle=True, random_state=seed)


def base_models():
    return {"logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=42)),
            "forest": RandomForestClassifier(n_estimators=60, max_depth=3, random_state=42, n_jobs=1),
            "svm": make_pipeline(StandardScaler(), SVC(C=1, kernel="rbf"))}


def check_probabilities(y, probabilities):
    y, p = np.asarray(y), np.asarray(probabilities, dtype=float)
    if y.ndim != 1 or p.ndim != 1 or len(y) != len(p) or not len(y) or not np.isin(y, [0, 1]).all() or not np.isfinite(p).all() or ((p < 0) | (p > 1)).any():
        raise ValueError("expected aligned binary labels and probabilities in [0, 1]")
    return y.astype(int), p


def classification_metrics(y, p, threshold=0.5):
    y, p = check_probabilities(y, p)
    if not np.isfinite(threshold) or threshold < 0 or threshold > np.nextafter(1.0, 2.0):
        raise ValueError("invalid threshold")
    pred = (p >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {"sensitivity": float(tp/(tp+fn)) if tp+fn else None,
            "specificity": float(tn/(tn+fp)) if tn+fp else None,
            "fpr": float(fp/(tn+fp)) if tn+fp else None,
            "fnr": float(fn/(tp+fn)) if tp+fn else None,
            "balanced_accuracy": float(balanced_accuracy_score(y,pred)) if len(np.unique(y)) == 2 else None,
            "mcc": float(matthews_corrcoef(y,pred)), "f1": float(f1_score(y,pred,zero_division=0)),
            "brier": float(brier_score_loss(y,p)), "log_loss": float(log_loss(y,p,labels=[0,1])),
            "roc_auc": float(roc_auc_score(y,p)) if len(np.unique(y)) == 2 else None,
            "average_precision": float(average_precision_score(y,p)) if y.sum() else None,
            "confusion_matrix": [[int(tn),int(fp)],[int(fn),int(tp)]]}


def reliability_bins(y, p, bins=5):
    y,p=check_probabilities(y,p)
    if not isinstance(bins,int) or bins < 1: raise ValueError("invalid bin count")
    labels=np.minimum((p*bins).astype(int),bins-1)
    return [{"bin": i, "count": int((labels==i).sum()),
             "mean_probability": float(p[labels==i].mean()) if (labels==i).any() else None,
             "positive_fraction": float(y[labels==i].mean()) if (labels==i).any() else None}
            for i in range(bins)]


def calibration_experiments(x_train, y_train):
    result, predictions = {}, {}
    for name, model in base_models().items():
        for method in ("sigmoid", "isotonic"):
            calibrated = CalibratedClassifierCV(estimator=clone(model), method=method, cv=folds(7), n_jobs=1)
            probs = cross_val_predict(calibrated, x_train, y_train, cv=folds(19), method="predict_proba", n_jobs=1)[:,1]
            key=name+"_"+method
            result[key]={"metrics": classification_metrics(y_train,probs), "bins": reliability_bins(y_train,probs)}
            predictions[key]=probs
    return result,predictions


def threshold_candidates(p):
    return np.unique(np.r_[0.0, np.asarray(p,dtype=float), np.nextafter(1.0,2.0)])


def threshold_table(y, p, *, thresholds=None, cost_fp=1.0, cost_fn=3.0):
    y,p=check_probabilities(y,p)
    if not np.isfinite(cost_fp) or not np.isfinite(cost_fn) or cost_fp < 0 or cost_fn < 0:
        raise ValueError("invalid costs")
    values=threshold_candidates(p) if thresholds is None else np.asarray(thresholds,dtype=float)
    if values.ndim != 1 or not len(values) or not np.isfinite(values).all() or ((values < 0) | (values > np.nextafter(1.,2.))).any(): raise ValueError("invalid thresholds")
    rows=[]
    for t in values:
        pred=p>=t
        tp=int(((y==1)&pred).sum()); fn=int(((y==1)&~pred).sum())
        tn=int(((y==0)&~pred).sum()); fp=int(((y==0)&pred).sum())
        sens=tp/(tp+fn) if tp+fn else None
        spec=tn/(tn+fp) if tn+fp else None
        precision=tp/(tp+fp) if tp+fp else 0.0
        f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.0
        rows.append({"threshold":float(t), "sensitivity":sens, "specificity":spec,
                     "precision":precision, "recall":sens, "f1":f1,
                     "youden":sens+spec-1 if sens is not None and spec is not None else None,
                     "cost":float(cost_fp*fp+cost_fn*fn)})
    return pd.DataFrame(rows)


def choose_threshold(y,p,criterion,*,min_sensitivity=.9,thresholds=None):
    if not 0<=min_sensitivity<=1: raise ValueError("invalid sensitivity")
    table=threshold_table(y,p,thresholds=thresholds)
    if criterion=="sensitivity":
        table=table[table["sensitivity"]>=min_sensitivity]
        if table.empty: return None
        return float(table.sort_values(["specificity","threshold"],ascending=[False,False]).iloc[0]["threshold"])
    if criterion not in ("f1","youden","cost"): raise ValueError("invalid criterion")
    table=table.dropna(subset=[criterion])
    if table.empty: return None
    return float(table.sort_values([criterion,"threshold"],ascending=[criterion=="cost",False]).iloc[0]["threshold"])


def nested_thresholds(x,y,criterion="f1"):
    y=pd.Series(np.asarray(y), index=x.index)
    results=[]
    for train_idx,val_idx in folds(99).split(x,y):
        xt,xv=x.iloc[train_idx],x.iloc[val_idx]; yt,yv=y.iloc[train_idx],y.iloc[val_idx]
        p=cross_val_predict(clone(base_models()["logistic"]),xt,yt,cv=folds(42),method="predict_proba")[:,1]
        threshold=choose_threshold(yt,p,criterion)
        model=clone(base_models()["logistic"]).fit(xt,yt)
        results.append({"threshold":threshold,"metrics":classification_metrics(yv,model.predict_proba(xv)[:,1],threshold)})
    return results


def local_contributions(model, x_one):
    if len(x_one)!=1: raise ValueError("expected one row")
    scaled=model.named_steps["standardscaler"].transform(x_one)[0]
    logistic=model.named_steps["logisticregression"]
    contributions=scaled*logistic.coef_[0]
    intercept=float(logistic.intercept_[0])
    score=float(model.decision_function(x_one)[0])
    if not np.isclose(intercept+contributions.sum(),score): raise ArithmeticError("contributions do not reconstruct score")
    return intercept,pd.Series(contributions,index=x_one.columns),score


def explain_models(x,y):
    a,b,ya,yb=train_test_split(x,y,test_size=.25,random_state=42,stratify=y)
    forest=base_models()["forest"].fit(a,ya)
    permutation=permutation_importance(forest,b,yb,n_repeats=10,random_state=42,scoring="accuracy",n_jobs=1)
    tree=DecisionTreeClassifier(max_depth=2,random_state=42).fit(a,ya)
    logistic=base_models()["logistic"].fit(a,ya)
    return {"forest":forest,"tree":tree,"logistic":logistic,"validation":b,"permutation":pd.Series(permutation.importances_mean,index=x.columns).sort_values(ascending=False)}


def bootstrap_intervals(y,p,*,n=500,seed=42):
    y,p=check_probabilities(y,p)
    if n < 1: raise ValueError("invalid replicate count")
    rng=np.random.default_rng(seed); values={"accuracy":[],"roc_auc":[]}
    for _ in range(n):
        idx=rng.integers(0,len(y),len(y)); yy=y[idx]; pp=p[idx]
        values["accuracy"].append(float(accuracy_score(yy,pp>=.5)))
        if len(np.unique(yy))==2: values["roc_auc"].append(float(roc_auc_score(yy,pp)))
    return {k:{"valid":len(v),"interval":np.percentile(v,[2.5,97.5]).tolist() if v else None} for k,v in values.items()}


def main():
    x,y=load_binary_wine(); xt,xv,yt,yv=split_wine(x,y)
    cal,pred=calibration_experiments(xt,yt)
    p=pred["logistic_sigmoid"]
    thresholds={k:choose_threshold(yt,p,k) for k in ("f1","youden","sensitivity","cost")}
    model=base_models()["logistic"].fit(xt,yt); benchmark=model.predict_proba(xv)[:,1]
    explanation=explain_models(xt,yt)
    out={"calibration":cal,"thresholds_training_oof":thresholds,"nested_threshold_f1":nested_thresholds(xt,yt),
         "benchmark_metrics":classification_metrics(yv,benchmark),"bootstrap_fixed_benchmark":bootstrap_intervals(yv,benchmark),
         "permutation_train_validation":explanation["permutation"].head().to_dict(),
         "forest_impurity":pd.Series(explanation["forest"].feature_importances_,index=xt.columns).nlargest(5).to_dict()}
    print(json.dumps(out,indent=2))


if __name__=="__main__":
    main()