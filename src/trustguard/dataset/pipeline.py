"""Generate and export paired synthetic trajectories; no fitting or imputation."""
from collections import Counter
from pathlib import Path
import csv, hashlib, json, math, re, tempfile
from trustguard.fault_injection.scenarios import run_fault_loop, metrics
from trustguard.communication.network import VirtualNetwork
from .generation import SPLITS
from .features import FEATURE_COLUMNS, FeatureExtractor

KEYS=('trajectory_id','tick')

def write_json(path,value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def write_csv(path,rows,columns=None):
    if columns is None: columns=list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=columns); w.writeheader(); w.writerows(rows)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare_rows(observed,labels,trajectory_id,group,mode):
    if mode not in ('reference','perturbed') or len(observed)!=len(labels) or not observed: raise ValueError('invalid trajectory')
    if [r['tick'] for r in observed]!=list(range(len(observed))) or [r['tick'] for r in labels]!=list(range(len(labels))): raise ValueError('observation/label tick mismatch')
    extractor=FeatureExtractor(); features=[]; targets=[]; seen=False
    for o,l in zip(observed,labels):
        if type(l['anomaly']) is not int or l['anomaly'] not in (0,1): raise ValueError('invalid label')
        exposure=l['anomaly']
        if mode=='reference' and exposure: raise ValueError('reference cannot be exposed')
        if exposure: seen=True
        phase='reference' if mode=='reference' else 'exposed' if exposure else 'post_event' if seen else 'pre_event'
        key=dict(trajectory_id=trajectory_id,tick=o['tick'])
        features.append(dict(**key,**extractor.update(o)))
        # Post-event behavior may still be abnormal, including estimator recovery or altered physical trajectory.
        targets.append(dict(**key,group_id=group.group_id,split=group.split,variant=mode,planned_kind=group.kind,
            anomaly=exposure,families=l['families'],kinds=l['kinds'],phase=phase,
            fit_eligible=int(group.split=='train' and mode=='reference'),evaluation_eligible=int(phase!='post_event')))
    if mode=='perturbed' and not seen: raise ValueError('perturbation not reached')
    return features,targets


def build_dataset(plan,root,run_name='j08',network_factory=VirtualNetwork,progress=print):
    """Export to fresh run-specific folders. Existing outputs are never overwritten."""
    root=Path(root).resolve(); root.mkdir(parents=True,exist_ok=True)
    if not re.fullmatch(r'j08(?:_[a-z0-9]+)*',run_name): raise ValueError('invalid run name')
    final=(root/'data/raw'/run_name,root/'data/processed'/run_name,root/'reports/test_results'/run_name.upper())
    if any(p.exists() for p in final): raise FileExistsError('output exists; choose a fresh --run-name j08_repeat')
    plan=list(plan)
    if not plan or len({g.group_id for g in plan})!=len(plan) or len({g.base['seed'] for g in plan})!=len(plan): raise ValueError('empty plan or duplicate group/seed')
    if any(g.split not in SPLITS for g in plan): raise ValueError('invalid split')
    features={s:[] for s in SPLITS}; labels={s:[] for s in SPLITS}; observations=[]; truths=[]; raw_labels=[]; manifest=[]; trajectory_metrics=[]
    for index,g in enumerate(plan,1):
        scenario=g.scenario(); manifest.append(g.metadata())
        for variant in ('reference','perturbed'):
            tid=g.group_id+'_'+variant
            result=run_fault_loop(scenario,variant=='perturbed',network_factory)
            truth,obs,lab,trace,invalid=result
            if invalid: raise ValueError('invalid CAN frame: '+tid)
            if variant=='reference' and any(r['network_events'] for r in obs): raise ValueError('unexpected reference network event: '+tid)
            f,l=prepare_rows(obs,lab,tid,g,variant)
            features[g.split].extend(f); labels[g.split].extend(l)
            observations.extend(dict(trajectory_id=tid,**r) for r in obs)
            truths.extend(dict(trajectory_id=tid,**r) for r in truth)
            raw_labels.extend(dict(trajectory_id=tid,**r) for r in lab)
            trajectory_metrics.append(dict(trajectory_id=tid,group_id=g.group_id,split=g.split,variant=variant,kind=g.kind,mode=g.mode,**metrics(result)))
        if index==1 or index%10==0 or index==len(plan): progress(f'[GROUP] {index}/{len(plan)} | trajectories={index*2} | observations={len(observations)}')
    nominal=[f for f,l in zip(features['train'],labels['train']) if l['fit_eligible']]
    if not nominal: raise ValueError('no nominal fit samples')
    all_features=[f for s in SPLITS for f in features[s]]
    all_labels=[l for s in SPLITS for l in labels[s]]
    if len({(f['trajectory_id'],f['tick']) for f in all_features})!=len(all_features): raise ValueError('duplicate sample key')
    summary=dict(schema_version='1.0',transport='python-can VirtualBus' if network_factory is VirtualNetwork else 'test double (not CAN validation)',
        groups=len(plan),trajectories=len(plan)*2,observations=len(all_features),feature_count=len(FEATURE_COLUMNS),nominal_fit_rows=len(nominal),
        splits={s:dict(groups=sum(g.split==s for g in plan),trajectories=sum(g.split==s for g in plan)*2,rows=len(features[s]),
            exposed_rows=sum(l['anomaly'] for l in labels[s]),evaluation_rows=sum(l['evaluation_eligible'] for l in labels[s]),
            post_event_rows=sum(l['phase']=='post_event' for l in labels[s]),phases=dict(Counter(l['phase'] for l in labels[s])),
            exposure_by_kind=dict(Counter(l['planned_kind'] for l in labels[s] if l['anomaly']))) for s in SPLITS},
        missing_by_feature={k:sum(f[k] is None for f in all_features) for k in FEATURE_COLUMNS},
        nominal_missing_by_feature={k:sum(f[k] is None for f in nominal) for k in FEATURE_COLUMNS},
        collision_counts={v:sum(m['collision'] for m in trajectory_metrics if m['variant']==v) for v in ('reference','perturbed')})
    # Verify numeric feature contract before publishing any outputs.
    if any(set(f)!=set(KEYS+FEATURE_COLUMNS) or any(f[k] is not None and not math.isfinite(f[k]) for k in FEATURE_COLUMNS) for f in all_features): raise ValueError('invalid feature export')
    with tempfile.TemporaryDirectory(prefix='j08_stage_',dir=root) as temp:
        raw,processed,report=(Path(temp)/p for p in ('raw','processed','report'))
        for p in (raw,processed,report): p.mkdir()
        write_csv(raw/'observations.csv',observations); write_csv(raw/'labels.csv',raw_labels); write_csv(raw/'ground_truth.csv',truths)
        write_json(raw/'trajectory_groups.json',manifest); write_json(raw/'trajectory_metrics.json',trajectory_metrics)
        write_json(processed/'feature_columns.json',dict(schema_version='1.0',key_columns=KEYS,feature_columns=FEATURE_COLUMNS,missing_representation='empty CSV field',dt_s=.1,history_samples=5))
        for split in SPLITS:
            write_csv(processed/f'{split}_features.csv',features[split],KEYS+FEATURE_COLUMNS)
            write_csv(processed/f'{split}_labels.csv',labels[split],('trajectory_id','tick','group_id','split','variant','planned_kind','anomaly','families','kinds','phase','fit_eligible','evaluation_eligible'))
        write_csv(processed/'train_nominal_features.csv',nominal,KEYS+FEATURE_COLUMNS)
        write_json(report/'summary.json',summary)
        write_json(report/'checksums.json',{(Path(section)/p.name).as_posix():sha256(p) for section,folder in (('raw',raw),('processed',processed),('report',report)) for p in sorted(folder.iterdir())})
        for src,dst in zip((raw,processed,report),final):
            dst.parent.mkdir(parents=True,exist_ok=True); src.rename(dst)
    return summary
