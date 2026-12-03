import csv,json,math
from collections import Counter,defaultdict
import pytest
from trustguard.dataset.generation import make_plan,KINDS,MODES,SPLITS
from trustguard.dataset.features import FeatureExtractor,FEATURE_COLUMNS
from trustguard.dataset.pipeline import build_dataset,prepare_rows,sha256

class MemoryNetwork:
    """Quantized test double, not a CAN validation."""
    def __init__(self): self.q=defaultdict(list); self.trace=[]; self.invalid=[]
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def send(self,name,values):
        values=dict(values)
        for k,p in [('Distance_m',3),('Quality',2),('Speed_mps',3),('Brake_pct',2)]:
            if k in values: values[k]=round(values[k],p)
        self.trace.append(dict(message=name,**values))
        for node in ('aeb','brake'): self.q[node].append((name,dict(values)))
    def receive(self,node): return self.q.pop(node,[])
    def drain(self): self.q.clear()

def obs(tick=0,r=30.,c=31.):
    return dict(tick=tick,radar_distance_m=r,camera_distance_m=c,fused_distance_m=.7*r+.3*c if r is not None and c is not None else None,
                radar_quality=1. if r is not None else 0.,camera_quality=1. if c is not None else 0.,ego_speed_mps=10.,radar_message_count=1,camera_message_count=1,
                radar_status='OK' if r is not None else 'DROPOUT',camera_status='OK' if c is not None else 'DROPOUT',radar_age_status='FRESH',camera_age_status='FRESH',fusion_status='NORMAL' if r is not None and c is not None else 'SINGLE_SOURCE' if r is not None or c is not None else 'UNAVAILABLE')

def test_plan_counts(): assert Counter(g.split for g in make_plan())==dict(train=126,validation=27,test=27)
@pytest.mark.parametrize('split',SPLITS)
def test_coverage(split):
    p=[g for g in make_plan() if g.split==split]; assert set(g.kind for g in p)==set(KINDS); assert set(g.mode for g in p)==set(MODES)
    assert len(set(g.group_id for g in p))==len(p)
def test_unique_ids_seeds():
    p=make_plan(); assert len({g.group_id for g in p})==len({g.base['seed'] for g in p})==180
def test_reproducible_plan(): assert make_plan()==make_plan()
def test_seed(): assert make_plan(seed=1)[0].base!=make_plan(seed=2)[0].base
@pytest.mark.parametrize('kw',[dict(seed=-1),dict(split_seed=True),dict(groups_per_kind=10),dict(groups_per_kind=220)])
def test_invalid_plan(kw):
    with pytest.raises(ValueError): make_plan(**kw)
def test_all_scenarios():
    for g in make_plan(): assert g.scenario().events

def test_feature_allowlist():
    o=obs(); o.update(anomaly=1,true_gap_m=999,visibility=.2,proposed_brake_pct=100,network_events='BrakeRequest:STALE',estimated_closing_mps=99)
    assert FeatureExtractor().update(o)==FeatureExtractor().update(obs()); assert len(FEATURE_COLUMNS)==len(set(FEATURE_COLUMNS))==39

def test_initial_history():
    f=FeatureExtractor().update(obs()); assert f['history_count_5']==1 and f['radar_closing_mps'] is None
@pytest.mark.parametrize('r,expected',[(29,10),(31,-10),(30,0)])
def test_closing(r,expected):
    e=FeatureExtractor();e.update(obs()); assert e.update(obs(1,r,31))['radar_closing_mps']==pytest.approx(expected)
def test_missing_not_zero():
    f=FeatureExtractor().update(obs(0,None,0)); assert f['radar_distance_m'] is None and f['radar_distance_m_missing']==1 and f['camera_distance_m']==0

def test_no_derivative_across_missing():
    e=FeatureExtractor();e.update(obs());e.update(obs(1,None,30));assert e.update(obs(2,28,29))['radar_closing_mps'] is None

def test_window_stats():
    e=FeatureExtractor();fs=[e.update(obs(i,30,30+i)) for i in range(6)];assert fs[-1]['history_count_5']==5 and fs[-1]['residual_mean_5']==3 and fs[-1]['residual_std_5']==pytest.approx(math.sqrt(2))
def test_causality():
    rows=[obs(i,30-i,31-i) for i in range(6)]; a=FeatureExtractor();b=FeatureExtractor();assert [a.update(x) for x in rows[:3]]==[b.update(x) for x in rows][:3]
def test_reset():
    e=FeatureExtractor();e.update(obs());e.update(obs(1));assert FeatureExtractor().update(obs())['history_count_5']==1
@pytest.mark.parametrize('changes',[dict(radar_quality=float('nan')),dict(radar_status='unknown'),dict(radar_message_count=-1),dict(ego_speed_mps=20),dict(fusion_status='UNAVAILABLE'),dict(camera_age_status='bad')])
def test_invalid_observation(changes):
    o=obs();o.update(changes)
    with pytest.raises(ValueError): FeatureExtractor().update(o)
def test_nonconsecutive():
    e=FeatureExtractor();e.update(obs())
    with pytest.raises(ValueError): e.update(obs(2))
def lab(i,a): return dict(tick=i,anomaly=a,families='SAFETY' if a else '',kinds='bias' if a else '')
def test_label_phases():
    g=next(g for g in make_plan() if g.split=='train');_,l=prepare_rows([obs(i) for i in range(4)],[lab(i,a) for i,a in enumerate([0,1,0,0])],'p',g,'perturbed');assert [x['phase'] for x in l]==['pre_event','exposed','post_event','post_event'];assert [x['evaluation_eligible'] for x in l]==[1,1,0,0];assert not any(x['fit_eligible'] for x in l)
def test_fit_reference_only():
    g=next(g for g in make_plan() if g.split=='train');_,l=prepare_rows([obs()],[lab(0,0)],'r',g,'reference');assert l[0]['fit_eligible']==1

def test_label_alignment():
    with pytest.raises(ValueError): prepare_rows([obs()],[lab(1,0)],'r',make_plan()[0],'reference')
def test_unreached_event():
    with pytest.raises(ValueError): prepare_rows([obs()],[lab(0,0)],'p',make_plan()[0],'perturbed')
def small_plan(): return [next(g for g in make_plan() if g.split==s) for s in SPLITS]
@pytest.fixture(scope='module')
def export(tmp_path_factory):
    root=tmp_path_factory.mktemp('j08');return root,build_dataset(small_plan(),root,network_factory=MemoryNetwork,progress=lambda _:None)
def read_csv(p):
    with p.open(newline='',encoding='utf-8') as f: return list(csv.DictReader(f))
def test_export_counts(export):
    _,s=export;assert s['groups']==3 and s['trajectories']==6 and s['observations']>0 and s['feature_count']==39

def test_export_disjoint(export):
    root,_=export;p=root/'data/processed/j08';groups=[{r['group_id'] for r in read_csv(p/f'{s}_labels.csv')} for s in SPLITS];assert sum(map(len,groups))==len(set.union(*groups))
def test_export_alignment(export):
    root,_=export;p=root/'data/processed/j08'
    for s in SPLITS:
        f=read_csv(p/f'{s}_features.csv');l=read_csv(p/f'{s}_labels.csv');assert [(x['trajectory_id'],x['tick']) for x in f]==[(x['trajectory_id'],x['tick']) for x in l];assert set(f[0])==set(('trajectory_id','tick',*FEATURE_COLUMNS))
def test_export_fit(export):
    root,s=export;p=root/'data/processed/j08';rows=read_csv(p/'train_nominal_features.csv');labels=read_csv(p/'train_labels.csv');assert len(rows)==s['nominal_fit_rows'];assert {(x['trajectory_id'],x['tick']) for x in rows}=={(x['trajectory_id'],x['tick']) for x in labels if x['fit_eligible']=='1' and x['anomaly']=='0' and x['variant']=='reference'}
def test_checksums(export):
    root,_=export;report=root/'reports/test_results/J08';checks=json.loads((report/'checksums.json').read_text());dirs={'raw':root/'data/raw/j08','processed':root/'data/processed/j08','report':report};assert all(sha256(dirs[k.split('/')[0]]/k.split('/')[-1])==v for k,v in checks.items())
def test_no_overwrite(export):
    root,_=export
    with pytest.raises(FileExistsError): build_dataset(small_plan(),root,network_factory=MemoryNetwork)
def test_virtual_can_dataset(tmp_path):
    result=build_dataset(small_plan(),tmp_path,progress=lambda _:None);assert result['transport']=='python-can VirtualBus' and result['nominal_fit_rows']>0
