import sys
from pathlib import Path
import numpy as np
import pytest
from sklearn.model_selection import cross_val_predict
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.learning.dataset import load_binary_wine, split_wine
from src.learning.evaluation_extended import (base_models, bootstrap_intervals, calibration_experiments,
    check_probabilities, choose_threshold, classification_metrics, explain_models, folds,
    local_contributions, nested_thresholds, reliability_bins, threshold_table)


def test_metrics_and_probability_checks():
    r=classification_metrics([0,0,1,1],[.1,.8,.3,.9])
    assert r["sensitivity"]==.5 and r["specificity"]==.5 and r["fpr"]==.5 and r["fnr"]==.5
    assert r["balanced_accuracy"]==.5 and r["mcc"]==0
    assert r["brier"]==pytest.approx((.01+.64+.49+.01)/4)
    for p in [[-.1,.5],[1.1,.5],[float("nan"),.5]]:
        with pytest.raises(ValueError): check_probabilities([0,1],p)
    r=classification_metrics([0,0],[.1,.2])
    assert r["sensitivity"] is None and r["roc_auc"] is None and r["average_precision"] is None


def test_thresholds_and_impossible_constraint():
    y=[0,0,1,1]; p=[.1,.3,.7,.9]
    assert choose_threshold(y,p,"f1")==choose_threshold(y,p,"f1")==.7
    assert choose_threshold(y,p,"sensitivity",min_sensitivity=1,thresholds=[.95,1.]) is None
    assert len(threshold_table(y,p,thresholds=[.5]))==1


def test_calibration_training_only(monkeypatch):
    from sklearn.calibration import CalibratedClassifierCV
    x,y=load_binary_wine(); train,test,yt,_=split_wine(x,y)
    original=CalibratedClassifierCV.fit
    seen=[]
    def checked(self, features, labels, **kwargs):
        assert set(features.index).isdisjoint(set(test.index))
        seen.append(set(features.index))
        assert len(features)<len(train)
        return original(self,features,labels,**kwargs)
    monkeypatch.setattr(CalibratedClassifierCV,"fit",checked)
    report,pred=calibration_experiments(train,yt)
    assert len(seen)==18 and len(report)==6 and len(pred["svm_sigmoid"])==len(train)
    assert sum(b["count"] for b in report["forest_isotonic"]["bins"])==len(train)


def test_nested_threshold_outer_training_only(monkeypatch):
    from sklearn.pipeline import Pipeline
    x,y=load_binary_wine(); train,test,yt,_=split_wine(x,y)
    original=Pipeline.fit
    sizes=[]
    def checked(self, features, labels=None, **kwargs):
        assert set(features.index).isdisjoint(set(test.index))
        sizes.append(len(features))
        return original(self,features,labels,**kwargs)
    monkeypatch.setattr(Pipeline,"fit",checked)
    result=nested_thresholds(train,yt)
    assert len(result)==3 and len(sizes)==12 and all(n < len(train) for n in sizes)


def test_explanations_and_bootstrap():
    x,y=load_binary_wine(); train,test,yt,ye=split_wine(x,y)
    e=explain_models(train,yt)
    assert len(e["permutation"])==x.shape[1] and len(e["tree"].feature_importances_)==x.shape[1]
    intercept,contributions,score=local_contributions(e["logistic"],e["validation"].iloc[[0]])
    assert intercept+contributions.sum()==pytest.approx(score)
    model=base_models()["logistic"].fit(train,yt)
    p=model.predict_proba(test)[:,1]
    assert bootstrap_intervals(ye,p,n=30,seed=42)==bootstrap_intervals(ye,p,n=30,seed=42)
    assert bootstrap_intervals([0,0],[.1,.2],n=10)["roc_auc"]["valid"]==0