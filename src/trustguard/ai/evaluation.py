"""Exposure-based row metrics and episode-level detection; no control actions."""
import numpy as np
from sklearn.metrics import roc_auc_score, average_precision_score


def binary(y,p):
    y=np.asarray(y,dtype=int); p=np.asarray(p,dtype=bool)
    if y.shape!=p.shape or not len(y) or not np.isin(y,[0,1]).all(): raise ValueError('invalid binary vectors')
    tp=int(((y==1)&p).sum()); fp=int(((y==0)&p).sum()); tn=int(((y==0)&~p).sum()); fn=int(((y==1)&~p).sum())
    div=lambda a,b:a/b if b else None
    return dict(tp=tp,fp=fp,tn=tn,fn=fn,precision=div(tp,tp+fp),recall=div(tp,tp+fn),f1=div(2*tp,2*tp+fp+fn),fpr=div(fp,fp+tn),accuracy=div(tp+tn,len(y)))


def calibrate(scores,y,max_fpr=.10):
    s=np.asarray(scores,float); y=np.asarray(y,int)
    if s.shape!=y.shape or set(y)!={0,1} or not np.isfinite(s).all() or not 0<=max_fpr<=1: raise ValueError('invalid calibration input')
    # Every distinct validation score is considered, plus an abstain-all threshold.
    order=np.argsort(-s,kind='stable'); z=s[order]; labels=y[order]
    ends=np.r_[np.flatnonzero(z[:-1]!=z[1:]),len(z)-1]
    tp=np.cumsum(labels)[ends]; fp=ends+1-tp; fn=int(y.sum())-tp; neg=int((y==0).sum())
    f1=2*tp/(2*tp+fp+fn); fpr=fp/neg
    candidates=[(0.,0.,float(np.nextafter(z[0],np.inf)))]
    candidates += [(float(f1[i]),-float(fpr[i]),float(z[ends[i]])) for i in range(len(ends)) if fpr[i]<=max_fpr]
    _,_,threshold=max(candidates)
    return threshold,binary(y,s>=threshold)


def evaluate(labels,pred,scores=None):
    pred=np.asarray(pred,bool)
    if len(labels)!=len(pred): raise ValueError('length mismatch')
    mask=np.array([int(l['evaluation_eligible'])==1 for l in labels]); y=np.array([int(l['anomaly']) for l in labels]); p=pred[mask]
    result=binary(y[mask],p)
    if scores is not None and len(set(y[mask]))==2:
        s=np.asarray(scores)[mask]; result.update(roc_auc=float(roc_auc_score(y[mask],s)),average_precision=float(average_precision_score(y[mask],s)))
    result['by_kind']={}
    for kind in sorted({l['planned_kind'] for l in labels}):
        k=mask & np.array([l['planned_kind']==kind for l in labels]); result['by_kind'][kind]=binary(y[k],pred[k])
    # Detection latency from each contiguous exposed episode. Misses are not assigned zero delay.
    episodes=[]; current=[]; last=None
    for i,l in enumerate(labels):
        key=(l['trajectory_id'],int(l['tick']))
        if current and (not y[i] or last is None or key[0]!=last[0] or key[1]!=last[1]+1): episodes.append(current); current=[]
        if y[i]: current.append(i)
        last=key
    if current: episodes.append(current)
    delays=[]
    for e in episodes:
        hits=[i for i in e if pred[i]]
        if hits: delays.append((int(labels[hits[0]]['tick'])-int(labels[e[0]]['tick']))*100)
    traj={l['trajectory_id'] for l in labels if int(l['anomaly'])}; hit={l['trajectory_id'] for l,v in zip(labels,pred) if int(l['anomaly']) and v}
    groups={l['group_id'] for l in labels if int(l['anomaly'])}; hitgroups={l['group_id'] for l,v in zip(labels,pred) if int(l['anomaly']) and v}
    result.update(episodes=len(episodes),episodes_detected=len(delays),episode_recall=len(delays)/len(episodes) if episodes else None,
                  delay_median_ms=float(np.median(delays)) if delays else None,delay_p95_ms=float(np.percentile(delays,95)) if delays else None,
                  exposed_trajectories=len(traj),detected_trajectories=len(hit),exposed_groups=len(groups),detected_groups=len(hitgroups),excluded_post_event=int((~mask).sum()))
    return result
