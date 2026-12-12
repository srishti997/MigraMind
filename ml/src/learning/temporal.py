"""Fictional temporal learning only; not a clinical model or production pipeline."""
from __future__ import annotations
import json
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, average_precision_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

WINDOWS=(3,7,14,30)
HORIZON=pd.Timedelta(hours=24)


def generate(seed=42, entities=6, days=100):
    rng=np.random.default_rng(seed)
    start=pd.Timestamp("2025-01-01",tz="UTC")
    rows=[]; events=[]; coverage=[]; cutoffs=[]
    for e in range(entities):
        entity=f"entity_{e:02d}"
        for d in range(days):
            day=start+pd.Timedelta(days=d)
            signal=2+np.sin(2*np.pi*d/7)+.004*d+rng.normal(0,.25)
            event=bool(rng.random()<(.08+.18*(signal>2.4)))
            observed=bool(rng.random()>=.12)
            covered=bool(rng.random()>=.08)
            if event:
                onset=day+pd.Timedelta(hours=12)
                events.append((entity,onset,onset+pd.Timedelta(hours=5)))
            coverage.append((entity,day,day+HORIZON,covered))
            cutoffs.append((entity,day))
            if observed:
                stamp=day+pd.Timedelta(hours=18)
                available=stamp+pd.Timedelta(hours=30 if rng.random()<.15 else 2)
                rows.append((entity,stamp,available,available,signal,int(event)))
                if rng.random()<.12:
                    revision=available+pd.Timedelta(hours=48)
                    rows.append((entity,stamp,available,revision,signal+.35,int(event)))
    obs=pd.DataFrame(rows,columns=["entity","observed_at","available_at","revised_at","value","event"])
    ev=pd.DataFrame(events,columns=["entity","start","end"])
    cov=pd.DataFrame(coverage,columns=["entity","start","end","complete"])
    cuts=pd.DataFrame(cutoffs,columns=["entity","cutoff"])
    return obs,ev,cov,cuts


def utc_timestamp(value):
    t=pd.Timestamp(value)
    if t.tzinfo is None: raise ValueError("timezone-aware timestamp required")
    return t.tz_convert("UTC")


def asof_history(observations, entity, cutoff):
    cutoff=utc_timestamp(cutoff)
    data=observations.loc[observations.entity.eq(entity)].copy()
    for col in ("observed_at","available_at","revised_at"):
        if not isinstance(data[col].dtype,pd.DatetimeTZDtype): raise ValueError("timezone-aware timestamps required")
    if ((data.available_at<data.observed_at)|(data.revised_at<data.available_at)).any():
        raise ValueError("invalid timestamp ordering")
    data=data[(data.observed_at<cutoff)&(data.available_at<=cutoff)&(data.revised_at<=cutoff)]
    if data.duplicated(["observed_at","revised_at"]).any(): raise ValueError("ambiguous revision")
    return data.sort_values(["observed_at","revised_at"]).drop_duplicates("observed_at",keep="last").sort_values("observed_at")


def features(observations,entity,cutoff):
    cutoff=utc_timestamp(cutoff)
    h=asof_history(observations,entity,cutoff)
    out={"entity":entity,"cutoff":cutoff,"lag_observation_1":float(h.value.iloc[-1]) if len(h) else np.nan,
         "missing_history":int(h.empty),"weekday_sin":float(np.sin(2*np.pi*cutoff.weekday()/7)),
         "weekday_cos":float(np.cos(2*np.pi*cutoff.weekday()/7))}
    for days in WINDOWS:
        w=h[h.observed_at>=cutoff-pd.Timedelta(days=days)]
        out[f"mean_{days}d"]=float(w.value.mean()) if len(w) else np.nan
        out[f"std_{days}d"]=float(w.value.std()) if len(w)>1 else np.nan
        out[f"min_{days}d"]=float(w.value.min()) if len(w) else np.nan
        out[f"max_{days}d"]=float(w.value.max()) if len(w) else np.nan
        out[f"events_{days}d"]=int(w.event.sum()) if len(w) else np.nan
        out[f"coverage_{days}d"]=len(w.observed_at.dt.floor("D").unique())/days
    out["expanding_mean"]=float(h.value.mean()) if len(h) else np.nan
    out["ewm_observation_mean"]=float(h.value.ewm(alpha=.3,adjust=False).mean().iloc[-1]) if len(h) else np.nan
    prior=h[h.event.eq(1)]
    out["hours_since_observed_event"]=float((cutoff-prior.observed_at.iloc[-1]).total_seconds()/3600) if len(prior) else np.nan
    return out


def target(events,coverage,entity,cutoff):
    cutoff=utc_timestamp(cutoff); end=cutoff+HORIZON
    e=events[events.entity.eq(entity)]
    if ((e.start<=cutoff)&(e.end>cutoff)).any(): return "ongoing",None
    # Coverage is represented as a union of independently complete intervals.
    intervals=coverage[(coverage.entity.eq(entity))&(coverage.complete)&(coverage.end>cutoff)&(coverage.start<end)].sort_values("start")
    covered_until=cutoff
    for row in intervals.itertuples():
        if row.start>covered_until: break
        covered_until=max(covered_until,row.end)
        if covered_until>=end: break
    if covered_until<end: return "unknown",None
    return "eligible",int(((e.start>cutoff)&(e.start<=end)).any())


def build_dataset(obs,events,coverage,cutoffs):
    rows=[]; counts={"ongoing":0,"unknown":0,"eligible":0}
    for row in cutoffs.itertuples(index=False):
        state,label=target(events,coverage,row.entity,row.cutoff)
        counts[state]+=1
        if state=="eligible": rows.append({**features(obs,row.entity,row.cutoff),"target":label,"target_end":row.cutoff+HORIZON})
    return pd.DataFrame(rows),counts


def purged_split(data,train_end,validation_end):
    train_end,validation_end=utc_timestamp(train_end),utc_timestamp(validation_end)
    if train_end>=validation_end: raise ValueError("invalid chronological boundaries")
    return (data[data.target_end<=train_end].copy(),
            data[(data.cutoff>=train_end)&(data.target_end<=validation_end)].copy(),
            data[data.cutoff>=validation_end].copy())


def temporal_folds(data, starts, *, train_days=None, validation_days=10):
    for start in starts:
        start=utc_timestamp(start)
        train=data[data.target_end<=start]
        if train_days is not None: train=train[train.cutoff>=start-pd.Timedelta(days=train_days)]
        validation=data[(data.cutoff>=start)&(data.target_end<=start+pd.Timedelta(days=validation_days))]
        yield train.copy(),validation.copy()


def entity_split(data,held_out):
    train=data[~data.entity.isin(held_out)].copy()
    test=data[data.entity.isin(held_out)].copy()
    if not len(train) or not len(test) or set(train.entity)&set(test.entity): raise ValueError("invalid entity split")
    return train,test


def sequences(obs,examples,*,steps=7):
    if not isinstance(steps,int) or steps<1: raise ValueError("invalid sequence length")
    arrays=[]; masks=[]; labels=[]; ids=[]; times=[]
    for row in examples.itertuples(index=False):
        cutoff=utc_timestamp(row.cutoff)
        if cutoff!=cutoff.floor("D"): raise ValueError("sequence cutoffs must be UTC midnight")
        h=asof_history(obs,row.entity,cutoff)
        sequence=np.zeros((steps,1),dtype=float); mask=np.zeros((steps,1),dtype=bool)
        for i in range(steps):
            day=cutoff-pd.Timedelta(days=steps-i)
            w=h[(h.observed_at>=day)&(h.observed_at<day+pd.Timedelta(days=1))]
            if len(w): sequence[i,0]=w.value.iloc[-1]; mask[i,0]=True
        arrays.append(sequence); masks.append(mask); labels.append(row.target); ids.append(row.entity); times.append(cutoff)
    return (np.asarray(arrays).reshape(-1,steps,1),np.asarray(masks,dtype=bool).reshape(-1,steps,1),
            np.asarray(labels),np.asarray(ids),pd.DatetimeIndex(times))


FEATURES=["lag_observation_1","mean_3d","mean_7d","events_7d","coverage_7d","missing_history","weekday_sin","weekday_cos"]


def evaluate_predictions(y,p):
    y=np.asarray(y,dtype=int); p=np.asarray(p,dtype=float); pred=p>=.5
    if len(y)==0: raise ValueError("empty evaluation")
    negatives=(y==0)
    return {"n":len(y),"accuracy":float(accuracy_score(y,pred)), "precision":float(precision_score(y,pred,zero_division=0)),
            "recall":float(recall_score(y,pred,zero_division=0)),"f1":float(f1_score(y,pred,zero_division=0)),
            "roc_auc":float(roc_auc_score(y,p)) if len(np.unique(y))==2 else None,
            "average_precision":float(average_precision_score(y,p)) if y.sum() else None,
            "brier":float(brier_score_loss(y,p)), "false_alarms_per_period":float((pred&negatives).sum()/len(y))}


def experiments(data):
    start=pd.Timestamp("2025-01-01",tz="UTC")
    known=data[data.entity.isin(["entity_00","entity_01","entity_02","entity_03"])]
    unseen=data[data.entity.isin(["entity_04","entity_05"])]
    train,val,test=purged_split(known,start+pd.Timedelta(days=65),start+pd.Timedelta(days=80))
    # Ensure unseen evaluation is also in the later future.
    unseen=unseen[unseen.cutoff>=start+pd.Timedelta(days=80)]
    if min(len(train),len(val),len(test),len(unseen))==0: raise ValueError("empty partition")
    models={"prevalence":DummyClassifier(strategy="prior"),
            "logistic":make_pipeline(SimpleImputer(strategy="median",keep_empty_features=True),StandardScaler(),LogisticRegression(max_iter=1000,random_state=42)),
            "forest":make_pipeline(SimpleImputer(strategy="median",keep_empty_features=True),RandomForestClassifier(n_estimators=40,max_depth=3,random_state=42,n_jobs=1)),
            "boosting":make_pipeline(SimpleImputer(strategy="median",keep_empty_features=True),GradientBoostingClassifier(n_estimators=40,max_depth=1,random_state=42))}
    # Candidate settings are chosen on chronological validation, never the later test.
    candidates={"logistic":[.1,1.],"forest":[2,3],"boosting":[.05,.1]}
    report={}
    for name,model in models.items():
        best=None; best_loss=float("inf")
        for value in candidates.get(name,[None]):
            if name=="logistic": model.set_params(logisticregression__C=value)
            if name=="forest": model.set_params(randomforestclassifier__max_depth=value)
            if name=="boosting": model.set_params(gradientboostingclassifier__learning_rate=value)
            model.fit(train[FEATURES],train.target)
            loss=brier_score_loss(val.target,model.predict_proba(val[FEATURES])[:,1])
            if loss<best_loss: best_loss=loss; best=value
        if name=="logistic": model.set_params(logisticregression__C=best)
        if name=="forest": model.set_params(randomforestclassifier__max_depth=best)
        if name=="boosting": model.set_params(gradientboostingclassifier__learning_rate=best)
        combined=pd.concat([train,val])
        model.fit(combined[FEATURES],combined.target)
        report[name]={"selected":best,"chronological":evaluate_predictions(test.target,model.predict_proba(test[FEATURES])[:,1]),
                      "unseen_entity":evaluate_predictions(unseen.target,model.predict_proba(unseen[FEATURES])[:,1])}
    for label,frame in (("chronological",test),("unseen_entity",unseen)):
        # Missing historical observations remain unknown; fallback is training prevalence.
        p=(frame.events_7d/(7*frame.coverage_7d.replace(0,np.nan))).fillna(train.target.mean()).clip(0,1)
        report.setdefault("recent_frequency",{})[label]=evaluate_predictions(frame.target,p)
    return report,{"train":len(train),"validation":len(val),"test":len(test),"unseen":len(unseen)}


def main():
    obs,ev,cov,cuts=generate(); data,counts=build_dataset(obs,ev,cov,cuts)
    report,partitions=experiments(data)
    sequence,mask,_,_,_=sequences(obs,data.head(12))
    print(json.dumps({"counts":counts,"observations":len(obs),"events":len(ev),"partitions":partitions,
                      "sequence_shape":sequence.shape,"observed_mask_fraction":float(mask.mean()),"models":report},indent=2))


if __name__=="__main__":
    main()