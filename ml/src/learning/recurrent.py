"""CPU-only fictional recurrent sequence learning; not clinical forecasting."""
from __future__ import annotations
import copy
import json
import time
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from .temporal import generate, build_dataset, sequences, purged_split, experiments
from .evaluation_extended import choose_threshold, classification_metrics

torch.set_num_threads(1)


def seed_everything(seed=42):
    np.random.seed(seed); torch.manual_seed(seed); torch.use_deterministic_algorithms(True)


def numpy_rnn_forward(x, wx, wh, bias):
    hidden=np.zeros((x.shape[0],wh.shape[0]))
    states=[]
    for t in range(x.shape[1]):
        hidden=np.tanh(x[:,t,:]@wx+hidden@wh+bias)
        states.append(hidden.copy())
    return np.stack(states,axis=1)


class SequenceClassifier(nn.Module):
    def __init__(self, kind, inputs=2, hidden=8):
        super().__init__()
        recurrent={"rnn":nn.RNN,"lstm":nn.LSTM,"gru":nn.GRU}
        if kind not in recurrent: raise ValueError("unknown recurrent kind")
        self.recurrent=recurrent[kind](inputs,hidden,batch_first=True)
        self.output=nn.Linear(hidden,1)

    def forward(self,x):
        # No hidden state is passed: independent batches begin at zero state.
        states,_=self.recurrent(x)
        return self.output(states[:,-1,:]).squeeze(-1)


def fit_normalizer(values,mask):
    observed=values[mask]
    if not len(observed): raise ValueError("training history has no observations")
    mean=float(observed.mean()); std=float(observed.std())
    return mean, std if std>1e-12 else 1.0


def transform_sequences(values,mask,normalizer):
    mean,std=normalizer
    if values.shape!=mask.shape or values.ndim!=3 or values.shape[2]!=1: raise ValueError("invalid sequence shape")
    scaled=np.where(mask,(values-mean)/std,0.)
    return np.concatenate([scaled,mask.astype(float)],axis=2).astype(np.float32)


def train_sequence(model,x_train,y_train,x_val,y_val,*,epochs=45,patience=7,lr=.01,batch_size=32,seed=42):
    seed_everything(seed)
    loader=DataLoader(TensorDataset(torch.tensor(x_train,dtype=torch.float32),torch.tensor(y_train,dtype=torch.float32)),
                      batch_size=batch_size,shuffle=True,generator=torch.Generator().manual_seed(seed))
    xv=torch.tensor(x_val,dtype=torch.float32); yv=torch.tensor(y_val,dtype=torch.float32)
    loss_fn=nn.BCEWithLogitsLoss(); optimizer=torch.optim.Adam(model.parameters(),lr=lr)
    best=float("inf"); best_state=None; best_epoch=0; stale=0; history=[]; start=time.perf_counter()
    for epoch in range(epochs):
        model.train(); total=0.
        for xb,yb in loader:
            optimizer.zero_grad(set_to_none=True)
            loss=loss_fn(model(xb),yb); loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(),1.0); optimizer.step()
            total+=float(loss.detach())*len(xb)
        model.eval()
        with torch.inference_mode(): val=float(loss_fn(model(xv),yv))
        history.append({"train_loss":total/len(x_train),"validation_loss":val})
        if val < best-1e-6:
            best=val; best_state=copy.deepcopy(model.state_dict()); best_epoch=epoch+1; stale=0
        else:
            stale+=1
            if stale>=patience: break
    if best_state is None: raise ValueError("no finite validation state")
    model.load_state_dict(best_state); model.eval()
    return {"history":history,"best_epoch":best_epoch,"seconds":time.perf_counter()-start,"best_validation_loss":best}


def predict(model,x):
    model.eval()
    with torch.inference_mode():
        return torch.sigmoid(model(torch.tensor(x,dtype=torch.float32))).numpy()


def known_dependency(seed=42):
    rng=np.random.default_rng(seed)
    x=np.zeros((128,7,2),dtype=np.float32)
    signs=rng.choice([-1.,1.],size=128)
    x[:,0,0]=signs; x[:,:,1]=1
    y=(signs>0).astype(np.float32)
    return x,y


def temporal_arrays(steps=7):
    obs,events,coverage,cutoffs=generate()
    data,counts=build_dataset(obs,events,coverage,cutoffs)
    start=pd.Timestamp("2025-01-01",tz="UTC")
    known=data[data.entity.isin(["entity_00","entity_01","entity_02","entity_03"])]
    unseen=data[(data.entity.isin(["entity_04","entity_05"]))&(data.cutoff>=start+pd.Timedelta(days=80))]
    train,val,test=purged_split(known,start+pd.Timedelta(days=65),start+pd.Timedelta(days=80))
    parts={"train":train,"validation":val,"chronological":test,"unseen":unseen}
    arrays={}
    for name,frame in parts.items():
        values,mask,y,ids,times=sequences(obs,frame,steps=steps)
        arrays[name]={"values":values,"mask":mask,"y":y.astype(np.float32),"ids":ids,"cutoffs":times,"frame":frame}
    norm=fit_normalizer(arrays["train"]["values"],arrays["train"]["mask"])
    for part in arrays.values(): part["x"]=transform_sequences(part["values"],part["mask"],norm)
    return arrays,counts,norm


def score_summary(y,p,threshold):
    metrics=classification_metrics(y,p,threshold)
    tn,fp=metrics["confusion_matrix"][0]; fn,tp=metrics["confusion_matrix"][1]
    metrics["accuracy"]=(tn+tp)/len(y)
    metrics["precision"]=tp/(tp+fp) if tp+fp else None
    metrics["recall"]=metrics["sensitivity"]
    metrics["false_alarms_per_period"]=fp/len(y)
    metrics["positive_count"]=int(np.sum(y==1)); metrics["negative_count"]=int(np.sum(y==0))
    return metrics


def run_experiment(steps=7):
    arrays,coverage,norm=temporal_arrays(steps)
    train,val=arrays["train"],arrays["validation"]
    report={}; history={}
    for kind in ("rnn","lstm","gru"):
        seed_everything()
        model=SequenceClassifier(kind)
        fit=train_sequence(model,train["x"],train["y"],val["x"],val["y"])
        pval=predict(model,val["x"])
        thresholds={"default":.5, "validation_f1":choose_threshold(val["y"],pval,"f1"),
                    "validation_sensitivity_0_9":choose_threshold(val["y"],pval,"sensitivity",min_sensitivity=.9)}
        result={"parameters":sum(p.numel() for p in model.parameters()),"seconds":fit["seconds"],"best_epoch":fit["best_epoch"],
                "thresholds":thresholds,"partitions":{}}
        for name in ("train","validation","chronological","unseen"):
            y=arrays[name]["y"]; probs=predict(model,arrays[name]["x"])
            arrays[name].setdefault("predictions",{})[kind]=probs
            result["partitions"][name]={k:score_summary(y,probs,t) if t is not None else None for k,t in thresholds.items()}
        report[kind]=result; history[kind]=fit["history"]
    # Same values and masks flattened for classical models.
    for name,model in {"prevalence":DummyClassifier(strategy="prior"),
         "logistic":make_pipeline(StandardScaler(),LogisticRegression(max_iter=500,random_state=42)),
         "forest":RandomForestClassifier(n_estimators=40,max_depth=3,random_state=42,n_jobs=1),
         "boosting":GradientBoostingClassifier(n_estimators=40,max_depth=1,random_state=42)}.items():
        start=time.perf_counter(); model.fit(train["x"].reshape(len(train["x"]),-1),train["y"]); elapsed=time.perf_counter()-start
        pval=model.predict_proba(val["x"].reshape(len(val["x"]),-1))[:,1]
        thresholds={"default":.5,"validation_f1":choose_threshold(val["y"],pval,"f1"),
                    "validation_sensitivity_0_9":choose_threshold(val["y"],pval,"sensitivity",min_sensitivity=.9)}
        entry={"seconds":elapsed,"thresholds":thresholds,"partitions":{}}
        for pname in ("train","validation","chronological","unseen"):
            part=arrays[pname]; probs=model.predict_proba(part["x"].reshape(len(part["x"]),-1))[:,1]
            part.setdefault("predictions",{})[name]=probs
            entry["partitions"][pname]={k:score_summary(part["y"],probs,t) if t is not None else None for k,t in thresholds.items()}
        report[name]=entry
    # Recent-event count uses extra event information beyond the sequence measurement.
    for pname,part in arrays.items():
        f=part["frame"]
        p=(f.events_7d/(7*f.coverage_7d.replace(0,np.nan))).fillna(train["y"].mean()).clip(0,1).to_numpy()
        part.setdefault("predictions",{})["recent_frequency"]=p
        report.setdefault("recent_frequency",{"partitions":{}})["partitions"][pname]={"default":score_summary(part["y"],p,.5)}
    return report,history,coverage,norm,arrays


def main():
    report,history,coverage,norm,arrays=run_experiment()
    print(json.dumps({"coverage":coverage,"normalizer":norm,"partition_counts":{
        name:{"rows":len(part["y"]),"positive":int(part["y"].sum()),"negative":int(len(part["y"])-part["y"].sum())}
        for name,part in arrays.items()},"models":report},indent=2))


if __name__=="__main__":
    main()