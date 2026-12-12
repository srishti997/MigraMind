import sys
from pathlib import Path
import numpy as np
import pytest
import torch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.learning.recurrent import (SequenceClassifier, fit_normalizer, known_dependency,
    numpy_rnn_forward, predict, score_summary, seed_everything, train_sequence, transform_sequences)


def test_shapes_finite_gradient_and_independence():
    x=torch.ones((3,7,2))
    for kind in ("rnn","lstm","gru"):
        seed_everything(); model=SequenceClassifier(kind)
        logits=model(x)
        assert logits.shape==(3,) and torch.isfinite(logits).all()
        loss=torch.nn.BCEWithLogitsLoss()(logits,torch.tensor([0.,1.,0.]))
        loss.backward()
        assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in model.parameters())
        model.eval()
        with torch.inference_mode():
            assert torch.allclose(model(x[:1]),model(x[:1]))


def test_deterministic_initialization_and_numpy_forward():
    seed_everything(); a=SequenceClassifier("gru")
    seed_everything(); b=SequenceClassifier("gru")
    for p,q in zip(a.parameters(),b.parameters()): assert torch.equal(p,q)
    states=numpy_rnn_forward(np.ones((2,3,1)),np.ones((1,2)),np.eye(2),np.zeros(2))
    assert states.shape==(2,3,2) and np.isfinite(states).all()


def test_mask_and_training_only_normalization():
    values=np.array([[[1.],[0.]],[[3.],[999.]]])
    mask=np.array([[[True],[False]],[[True],[False]]])
    norm=fit_normalizer(values,mask)
    assert norm==(2.,1.)
    output=transform_sequences(values,mask,norm)
    assert output.shape==(2,2,2) and output[1,1].tolist()==[0.,0.]
    assert output[0,0].tolist()==[-1.,1.]
    with pytest.raises(ValueError): fit_normalizer(values,np.zeros_like(mask))


def test_known_dependency_learning_and_best_state():
    x,y=known_dependency()
    seed_everything(); model=SequenceClassifier("rnn")
    result=train_sequence(model,x[:96],y[:96],x[96:],y[96:],epochs=80,patience=12,lr=.01)
    p=predict(model,x[96:])
    assert ((p>=.5)==y[96:]).mean()>=.9
    with torch.inference_mode():
        observed=float(torch.nn.BCEWithLogitsLoss()(model(torch.tensor(x[96:])),torch.tensor(y[96:])))
    assert observed==pytest.approx(result["best_validation_loss"],abs=1e-6)
    assert 1<=result["best_epoch"]<=len(result["history"])<=80


def test_metric_safeguards():
    r=score_summary(np.array([0,0,1,1]),np.array([.1,.8,.3,.9]),.5)
    assert r["accuracy"]==.5 and r["specificity"]==.5 and r["false_alarms_per_period"]==.25
    assert r["confusion_matrix"]==[[1,1],[1,1]]

@pytest.mark.parametrize("steps",[7,14,30])
def test_lookback_sequence_dimensions(steps):
    import pandas as pd
    from src.learning.temporal import generate, sequences
    obs,_,_,cuts=generate(entities=2,days=35)
    ex=cuts[(cuts.entity=="entity_00") & (cuts.cutoff>=pd.Timestamp("2025-01-30",tz="UTC"))].head(1).copy()
    ex["target"]=0
    values,mask,y,ids,times=sequences(obs,ex,steps=steps)
    assert values.shape==(1,steps,1) and mask.shape==values.shape
    assert ids.tolist()==["entity_00"] and len(times)==1

def test_threshold_selection_uses_validation_only(monkeypatch):
    import pandas as pd
    from src.learning import recurrent as r
    rng=np.random.default_rng(123)
    parts={}
    for name,n in (("train",32),("validation",12),("chronological",10),("unseen",8)):
        x=rng.normal(size=(n,7,2)).astype(np.float32)
        y=(np.arange(n)%2).astype(np.float32)
        parts[name]={"x":x,"y":y,"frame":pd.DataFrame({"events_7d":np.zeros(n),"coverage_7d":np.ones(n)})}
    monkeypatch.setattr(r,"temporal_arrays",lambda steps: (parts,{"eligible":62,"unknown":0,"ongoing":0},(0.,1.)))
    original_choose=r.choose_threshold
    original_train=r.train_sequence
    seen=[]
    def checked(y,p,criterion,**kwargs):
        assert len(y)==len(parts["validation"]["y"])==len(p)
        seen.append(criterion)
        return original_choose(y,p,criterion,**kwargs)
    def short(*args,**kwargs):
        return original_train(*args,epochs=2,patience=1,**kwargs)
    monkeypatch.setattr(r,"choose_threshold",checked)
    monkeypatch.setattr(r,"train_sequence",short)
    report,_,_,_,_=r.run_experiment()
    assert len(seen)==14 and "rnn" in report

def test_early_stopping_restores_first_best_state():
    x,y=known_dependency()
    seed_everything(); model=SequenceClassifier("gru")
    initial={k:v.clone() for k,v in model.state_dict().items()}
    fit=train_sequence(model,x[:96],y[:96],x[96:],y[96:],epochs=10,patience=2,lr=0)
    assert fit["best_epoch"]==1 and len(fit["history"])==3
    for key,value in model.state_dict().items(): assert torch.equal(value,initial[key])