import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.learning.temporal import (asof_history, build_dataset, entity_split, features, generate,
                                    purged_split, sequences, target, temporal_folds)


def time(s): return pd.Timestamp(s,tz="UTC")


def records():
    return pd.DataFrame([
        ("a",time("2025-01-01 12:00"),time("2025-01-01 14:00"),time("2025-01-01 14:00"),2.,1),
        ("a",time("2025-01-01 12:00"),time("2025-01-01 14:00"),time("2025-01-04"),9.,1),
        ("a",time("2025-01-02 12:00"),time("2025-01-05"),time("2025-01-05"),4.,0),
        ("b",time("2025-01-01 12:00"),time("2025-01-01 14:00"),time("2025-01-01 14:00"),999.,1),
    ],columns=["entity","observed_at","available_at","revised_at","value","event"])


def test_generation_deterministic_sorted_timezone():
    a=generate(entities=2,days=12); b=generate(entities=2,days=12)
    for x,y in zip(a,b): pd.testing.assert_frame_equal(x,y)
    assert str(a[0].observed_at.dt.tz)=="UTC"
    assert a[0].groupby("entity").observed_at.apply(lambda s:s.is_monotonic_increasing).all()


def test_asof_lags_rolling_delays_revisions_and_future_invariance():
    data=records(); cutoff=time("2025-01-03")
    h=asof_history(data,"a",cutoff)
    assert list(h.value)==[2.]
    f=features(data,"a",cutoff)
    assert f["lag_observation_1"]==2 and f["mean_3d"]==2 and f["events_3d"]==1
    assert f["coverage_3d"]==pytest.approx(1/3)
    changed=data.copy(); changed.loc[1,"value"]=5000; changed.loc[2,"value"]=6000; changed.loc[3,"value"]=7000
    assert features(changed,"a",cutoff)==f
    assert asof_history(data,"a",time("2025-01-05 00:00")).value.iloc[0]==9
    assert len(asof_history(data,"a",time("2025-01-05 00:00")))==2
    with pytest.raises(ValueError): asof_history(data,"a",pd.Timestamp("2025-01-03"))


def test_unknown_ongoing_and_horizon_boundaries():
    c=time("2025-01-03")
    cov=pd.DataFrame([("a",c,c+pd.Timedelta(days=1),True)],columns=["entity","start","end","complete"])
    ev=pd.DataFrame([("a",c+pd.Timedelta(days=1),c+pd.Timedelta(days=1,hours=2))],columns=["entity","start","end"])
    assert target(ev,cov,"a",c)==("eligible",1)
    ev.loc[0,"start"]=c
    assert target(ev,cov,"a",c)==("ongoing",None)
    ev.loc[0,"start"]=c+pd.Timedelta(days=1,seconds=1)
    assert target(ev,cov,"a",c)==("eligible",0)
    cov.loc[0,"complete"]=False
    assert target(ev,cov,"a",c)==("unknown",None)


def test_purging_chronology_and_entity_split():
    data=pd.DataFrame({"entity":["a","a","b","b"],"cutoff":[time("2025-01-01"),time("2025-01-02"),time("2025-01-03"),time("2025-01-04")],
                       "target_end":[time("2025-01-02"),time("2025-01-03"),time("2025-01-04"),time("2025-01-05")],"target":[0,1,0,1]})
    tr,val,te=purged_split(data,time("2025-01-03"),time("2025-01-04"))
    assert len(tr)==2 and len(val)==1 and len(te)==1 and tr.target_end.max()<=val.cutoff.min()
    for a,b in temporal_folds(data,[time("2025-01-03")],train_days=1,validation_days=1):
        assert a.target_end.max()<=b.cutoff.min()
    a,b=entity_split(data,["b"]); assert set(a.entity).isdisjoint(set(b.entity))


def test_sequences_respect_entity_time_and_missing_masks():
    ex=pd.DataFrame({"entity":["a","b"],"cutoff":[time("2025-01-03"),time("2025-01-03")],"target":[1,0]})
    seq,mask,y,ids,times=sequences(records(),ex,steps=3)
    assert seq.shape==(2,3,1) and mask.shape==seq.shape
    assert seq[0,:,0].tolist()==[0,2,0] and mask[0,:,0].tolist()==[False,True,False]
    assert seq[1,1,0]==999 and y.tolist()==[1,0] and list(ids)==["a","b"]
    with pytest.raises(ValueError): sequences(records(),ex.assign(cutoff=[time("2025-01-03 12:00")]*2))

def test_preprocessing_does_not_fit_on_later_or_unseen_rows(monkeypatch):
    from sklearn.impute import SimpleImputer
    from src.learning.temporal import experiments, FEATURES
    start=time("2025-01-01")
    rows=[]
    for entity in range(6):
        for day in range(100):
            row={"entity":f"entity_{entity:02d}","cutoff":start+pd.Timedelta(days=day),
                 "target_end":start+pd.Timedelta(days=day+1),"target":int(day%7==0)}
            row.update({name:float(day%5) for name in FEATURES})
            row["coverage_7d"]=1.0
            rows.append(row)
    data=pd.DataFrame(rows)
    forbidden=set(data.index[(data.entity.isin(["entity_04","entity_05"])) | (data.cutoff>=start+pd.Timedelta(days=80))])
    seen=[]; original=SimpleImputer.fit
    def checked(self,x,y=None,**kwargs):
        assert set(x.index).isdisjoint(forbidden)
        seen.append(set(x.index))
        return original(self,x,y,**kwargs)
    monkeypatch.setattr(SimpleImputer,"fit",checked)
    report,parts=experiments(data)
    assert len(seen)>=3 and parts["test"] and parts["unseen"] and "logistic" in report

def test_ongoing_started_before_cutoff_and_finished_at_cutoff():
    c=time("2025-01-03")
    cov=pd.DataFrame([("a",c,c+pd.Timedelta(days=1),True)],columns=["entity","start","end","complete"])
    ev=pd.DataFrame([("a",c-pd.Timedelta(hours=2),c+pd.Timedelta(hours=2))],columns=["entity","start","end"])
    assert target(ev,cov,"a",c)==("ongoing",None)
    ev.loc[0,"end"]=c
    assert target(ev,cov,"a",c)==("eligible",0)


def test_known_onset_with_incomplete_coverage_is_unknown():
    c=time("2025-01-03")
    cov=pd.DataFrame([("a",c,c+pd.Timedelta(hours=12),True)],columns=["entity","start","end","complete"])
    ev=pd.DataFrame([("a",c+pd.Timedelta(hours=2),c+pd.Timedelta(hours=3))],columns=["entity","start","end"])
    assert target(ev,cov,"a",c)==("unknown",None)


def test_future_revision_does_not_change_prior_sequence():
    data=records()
    ex=pd.DataFrame({"entity":["a"],"cutoff":[time("2025-01-03")],"target":[1]})
    first=sequences(data,ex,steps=3)
    data.loc[1,"value"]=1e9
    data.loc[2,"value"]=-1e9
    second=sequences(data,ex,steps=3)
    np.testing.assert_array_equal(first[0],second[0])
    np.testing.assert_array_equal(first[1],second[1])