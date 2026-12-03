"""Verify generated dataset checksums, split isolation and nominal fitting subset."""
import argparse,csv,json,math,re
from pathlib import Path
from collections import Counter
from trustguard.dataset.pipeline import sha256
from trustguard.dataset.features import FEATURE_COLUMNS
from trustguard.dataset.generation import KINDS,SPLITS
ROOT=Path(__file__).resolve().parents[1]

def read(path):
    with path.open(encoding='utf-8',newline='') as f:
        reader=csv.DictReader(f); return reader.fieldnames,list(reader)

def require(condition,message):
    if not condition: raise ValueError(message)

def verify(root,run_name='j08',require_full=True):
    if not re.fullmatch(r'j08(?:_[a-z0-9]+)*',run_name): raise ValueError('invalid run name')
    root=Path(root); folders={'raw':root/'data/raw'/run_name,'processed':root/'data/processed'/run_name,'report':root/'reports/test_results'/run_name.upper()}
    p=folders['processed']; report=folders['report']; summary=json.loads((report/'summary.json').read_text(encoding='utf-8'))
    checks=json.loads((report/'checksums.json').read_text(encoding='utf-8'))
    required={'raw/observations.csv','raw/labels.csv','raw/ground_truth.csv','raw/trajectory_groups.json','raw/trajectory_metrics.json','processed/feature_columns.json','processed/train_nominal_features.csv','report/summary.json'} | {f'processed/{s}_{suffix}.csv' for s in SPLITS for suffix in ('features','labels')}
    require(set(checks)==required,'unexpected checksum inventory')
    for k,digest in checks.items():
        folder,name=k.split('/'); require(sha256(folders[folder]/name)==digest,'checksum mismatch: '+k)
    schema=json.loads((p/'feature_columns.json').read_text(encoding='utf-8')); require(schema['feature_columns']==list(FEATURE_COLUMNS),'wrong feature schema')
    groups={}; trajectory_splits={}; keys=set(); nominal_expected={}; total=0
    for split in SPLITS:
        columns,features=read(p/f'{split}_features.csv'); _,labels=read(p/f'{split}_labels.csv')
        require(columns==['trajectory_id','tick',*FEATURE_COLUMNS],'invalid feature columns')
        require(len(features)==len(labels)==summary['splits'][split]['rows'],'row count mismatch')
        kinds=set(); per_group={}; split_groups=set()
        for f,l in zip(features,labels):
            key=(f['trajectory_id'],f['tick']); require(key==(l['trajectory_id'],l['tick']) and key not in keys,'duplicate or misaligned key'); keys.add(key)
            g=l['group_id']; split_groups.add(g); require(groups.setdefault(g,split)==split and l['split']==split,'group leakage')
            require(trajectory_splits.setdefault(key[0],split)==split,'trajectory leakage')
            per_group.setdefault(g,set()).add(l['variant']); require(l['variant'] in ('reference','perturbed'),'unknown variant')
            require(l['anomaly'] in ('0','1'),'invalid label'); require(l['fit_eligible']==str(int(split=='train' and l['variant']=='reference')),'fit eligibility mismatch')
            require(l['evaluation_eligible']==str(int(l['phase']!='post_event')),'evaluation eligibility mismatch')
            if l['anomaly']=='1':
                require(l['variant']=='perturbed' and l['phase']=='exposed','invalid exposure'); kinds.add(l['planned_kind'])
            if l['fit_eligible']=='1':
                require(l['anomaly']=='0','contaminated fit data'); nominal_expected[key]=f
            require(all(f[k]=='' or math.isfinite(float(f[k])) for k in FEATURE_COLUMNS),'nonfinite feature')
        require(all(v=={'reference','perturbed'} for v in per_group.values()),'incomplete trajectory pair')
        require(len(split_groups)==summary['splits'][split]['groups'],'group count mismatch')
        if require_full: require(kinds==set(KINDS),'missing anomaly category in '+split)
        total+=len(features)
    _,nominal=read(p/'train_nominal_features.csv'); actual={(f['trajectory_id'],f['tick']):f for f in nominal}
    require(len(nominal)==len(actual)==summary['nominal_fit_rows'] and actual==nominal_expected,'invalid nominal fit subset')
    require(total==summary['observations'] and len(groups)==summary['groups'] and len(trajectory_splits)==summary['trajectories'],'total count mismatch')
    if require_full:
        n=len(groups); require(n>=180 and Counter(groups.values())==dict(train=n*70//100,validation=n*15//100,test=n*15//100),'split ratio mismatch')
    return summary

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run-name',default='j08');a=parser.parse_args(); s=verify(ROOT,a.run_name)
    print(f'[PASS] Checksums, grouped splits, feature schema and fit subset verified | {s["observations"]} observations | {s["feature_count"]} features',flush=True)
if __name__=='__main__':main()
