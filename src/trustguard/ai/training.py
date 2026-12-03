"""Train only on J08 nominal fit file, calibrate on validation, then evaluate test."""
import csv,json,math,time,re,tempfile,hashlib,platform
from pathlib import Path
import numpy as np
import sklearn
from trustguard.dataset.features import FEATURE_COLUMNS
from .detector import Detector,rule_reasons
from .evaluation import calibrate,evaluate


def read(path):
    with path.open(encoding='utf-8',newline='') as f: return list(csv.DictReader(f))


def features(rows):
    expected={'trajectory_id','tick',*FEATURE_COLUMNS}
    if not rows or any(set(r)!=expected for r in rows): raise ValueError('invalid feature file schema')
    return [{k:r[k] for k in FEATURE_COLUMNS} for r in rows]


def load_split(folder,split):
    rows=read(folder/f'{split}_features.csv'); labels=read(folder/f'{split}_labels.csv')
    if [(r['trajectory_id'],r['tick']) for r in rows]!=[(l['trajectory_id'],l['tick']) for l in labels]: raise ValueError('misaligned labels')
    if any(l['split']!=split for l in labels): raise ValueError('wrong split')
    return features(rows),labels


def dump(path,value): path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def train(root,dataset_run,run_name,config,verified_summary,*,allow_test_double=False,progress=print):
    root=Path(root)
    if not re.fullmatch(r'j08(?:_[a-z0-9]+)*',dataset_run) or not re.fullmatch(r'j09(?:_[a-z0-9]+)*',run_name): raise ValueError('invalid run name')
    if verified_summary['transport']!='python-can VirtualBus' and not allow_test_double: raise ValueError('requires J08 VirtualBus dataset; preview requires explicit flag')
    if verified_summary['transport']!='python-can VirtualBus' and run_name=='j09': raise ValueError('preview requires distinct --run-name')
    folder=root/'data/processed'/dataset_run
    report=root/'reports/test_results'/run_name.upper(); model_dir=root/'models'/run_name
    if report.exists() or model_dir.exists(): raise FileExistsError('output exists; use a fresh run name')
    nominal=features(read(folder/'train_nominal_features.csv'))
    val,vl=load_split(folder,'validation'); mask=np.array([int(l['evaluation_eligible'])==1 for l in vl]); y=np.array([int(l['anomaly']) for l in vl])[mask]
    if len(nominal)!=verified_summary['nominal_fit_rows']: raise ValueError('wrong nominal fit count')
    trials=[]; best=None
    for i,p in enumerate(config['candidates']):
        d=Detector.fit(nominal,seed=config['seed'],**p); scores=d.score(val); t,m=calibrate(scores[mask],y,config['max_validation_fpr']); d.threshold=t
        trial=dict(params=p,threshold=t,validation=m); trials.append(trial)
        progress(f'[CANDIDATE {i+1}] {p} threshold={t:.6f} F1={m["f1"]:.4f} FPR={m["fpr"]:.4f}')
        key=(m['f1'],-m['fpr'],-i)
        if best is None or key>best[0]: best=(key,d,i)
    _,detector,selected=best
    # No test feature/label influences candidate selection. J08 verifier checks integrity only.
    test,tl=load_split(folder,'test')
    result=dict(dataset_run=dataset_run,transport=verified_summary['transport'],fit_rows=len(nominal),feature_count=len(FEATURE_COLUMNS),
                dataset_checksums_sha256=hashlib.sha256((root/'reports/test_results'/dataset_run.upper()/'checksums.json').read_bytes()).hexdigest(),
                config=config,selected_candidate=selected+1,threshold=detector.threshold,trials=trials,sklearn_version=sklearn.__version__,python_version=platform.python_version(),metrics={})
    report.parent.mkdir(parents=True,exist_ok=True); model_dir.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as temp:
        r=Path(temp)/'report'; m=Path(temp)/'model'; r.mkdir();m.mkdir()
        for split,rows,labels in [('validation',val,vl),('test',test,tl)]:
            scores=detector.score(rows); ai=scores>=detector.threshold; reasons=[rule_reasons(row) for row in rows]; rule=np.array([bool(v) for v in reasons])
            result['metrics'][split]={'isolation_forest':evaluate(labels,ai,scores),'rules':evaluate(labels,rule),'or_comparison':evaluate(labels,ai|rule)}
            with (r/f'{split}_predictions.csv').open('w',encoding='utf-8',newline='') as f:
                keys=['trajectory_id','tick','group_id','planned_kind','phase','anomaly','evaluation_eligible','score','ai_alert','rule_alert','or_alert','rule_reasons']; w=csv.DictWriter(f,fieldnames=keys);w.writeheader()
                for l,s,a,b,why in zip(labels,scores,ai,rule,reasons): w.writerow(dict(**{k:l[k] for k in keys[:7]},score=float(s),ai_alert=int(a),rule_alert=int(b),or_alert=int(a or b),rule_reasons=';'.join(why)))
            progress(f'[EVAL] {split}: '+str({k:{x:v[x] for x in ('f1','fpr','recall')} for k,v in result['metrics'][split].items()}))
        artifact=m/'isolation_forest.joblib'; detector.save(artifact); loaded=Detector.load(artifact)
        if not np.array_equal(detector.score(test[:10]),loaded.score(test[:10])): raise ValueError('serialization mismatch')
        # One-row inference including validation and imputation, excluding extraction, I/O and CAN.
        loaded.score(test[:1]); timings=[]
        for row in test[:100]:
            start=time.perf_counter_ns(); loaded.predict([row]); timings.append((time.perf_counter_ns()-start)/1e6)
        result['latency_ms']=dict(n=len(timings),median=float(np.median(timings)),p95=float(np.percentile(timings,95)),max=max(timings),scope='single-row feature-to-alert; no feature extraction or bus; not real-time guarantee')
        result['artifact_sha256']=hashlib.sha256(artifact.read_bytes()).hexdigest()
        dump(m/'model_card.json',dict(feature_columns=list(FEATURE_COLUMNS),medians=detector.medians.tolist(),threshold=detector.threshold,sklearn_version=sklearn.__version__,training='J08 reference Train only',purpose='anomaly alert only; not brake control',dataset_checksums_sha256=result['dataset_checksums_sha256']))
        dump(r/'summary.json',result)
        r.rename(report);m.rename(model_dir)
    progress('[PASS] Model saved and reloaded; validation/test reports exported.')
    return result
