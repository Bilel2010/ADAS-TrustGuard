import json,csv
from pathlib import Path
from dataclasses import replace
import pytest
from trustguard.evaluation.benchmark import build_plan,run_case,evaluate,aggregate,requirement_evidence,verify,alarm,ratio,ROOT
from trustguard.system.service import SimulationService
from test_j07_faults import MemoryNetwork
from test_j10_supervisor import FixedDetector

CFG=dict(seed=12122026,split_seed=12012,groups_per_kind=2)
# Avoid dependence on a generated full dataset in automated unit tests.
@pytest.fixture
def planroot(tmp_path):
    import shutil
    d=tmp_path/'data/raw/j08'; d.mkdir(parents=True); (d/'trajectory_groups.json').write_text(json.dumps([{'base':{'seed':20261203,'dynamics':{'name':'train'}}}]))
    shutil.copytree(ROOT/'scenarios/j07',tmp_path/'scenarios/j07'); return tmp_path

@pytest.fixture
def plan(planroot): return build_plan(CFG,planroot)

def test_plan_counts(plan):
    cases,meta=plan; assert len(cases)==len(meta)==47
    assert sum(c.cohort=='fresh' for c in cases)==36

def test_plan_reproducible(planroot): assert build_plan(CFG,planroot)==build_plan(CFG,planroot)

def test_group_pairs(plan):
    from collections import Counter
    cases=[c for c in plan[0] if c.cohort=='fresh']; assert set(Counter(c.group for c in cases).values())=={2}
    for ref in cases[::2]:
        pert=next(c for c in cases if c.group==ref.group and c.variant=='perturbed'); assert ref.scenario.base==pert.scenario.base and not ref.scenario.events and pert.scenario.events

def test_plan_diverse(plan):
    meta=[x for x in plan[1] if x['cohort']=='fresh']; assert len({x['kind'] for x in meta})==9 and len({x['motion'] for x in meta})==3

def test_overlap_rejected(planroot):
    with pytest.raises(ValueError,match='overlaps'): build_plan(dict(CFG,seed=20261203),planroot)

@pytest.mark.parametrize('bad',[0,4,True])
def test_invalid_plan(planroot,bad):
    with pytest.raises(ValueError): build_plan(dict(CFG,groups_per_kind=bad),planroot)

@pytest.mark.parametrize('mode,expected',[('A',True),('B',False),('C',False)])
def test_alarm_semantics(mode,expected): assert alarm(dict(fusion_status='INCONSISTENT',network_events='',supervisor_state='NORMAL'),mode)==expected

@pytest.mark.parametrize('i',[0,8,10,11,12,15,20,28,40,46])
def test_j12_comparison(plan,i):
    case=plan[0][i]; service=SimulationService(network_factory=MemoryNetwork,detector=FixedDetector(.9)); out=run_case(service,case)
    assert out['B'].trajectory==out['C'].trajectory
    for m,r in out.items():
        row,ep=evaluate(case,r); assert row['tp']+row['fn']==sum(bool(x['exposure']) for x in r.decisions)
        assert row['tp']+row['fp']+row['tn']+row['fn']<=row['cycles']
        assert row['detected_episodes']<=row['episodes'] and row['episodes']==len(ep)
        assert row['false_brake_proxy_cycles'] is None or row['false_brake_proxy_cycles']<=row['brake_cycles']

def test_zero_denominator(): assert ratio(0,0) is None and ratio(1,2)==.5

def test_aggregate_empty():
    a=aggregate([],[]); assert a['all']['A']['collision_rate'] is None and a['fresh']['C']['recall'] is None

def test_requirement_unknown():
    r=requirement_evidence(ROOT); assert len(r)==13 and {x['status'] for x in r}=={'EVIDENCE_INCOMPLETE'}

def test_evidence_pass_and_fail(tmp_path):
    x=tmp_path/'j.xml'; x.write_text('<testsuite><testcase name="test_tc05_both_missing"/><testcase name="test_tc07_recovery"><failure/></testcase></testsuite>')
    r={x['test']:x for x in requirement_evidence(ROOT,x)}; assert r['TC-05']['status']=='TEST_EVIDENCE_PASSED' and r['TC-07']['status']=='EVIDENCE_INCOMPLETE'

def test_verify_inventory(tmp_path):
    (tmp_path/'checksums.json').write_text('{}');
    with pytest.raises(ValueError,match='inventory'): verify(tmp_path)

@pytest.mark.parametrize('i',[12,20,46])
def test_virtual_can_j12(plan,i):
    case=plan[0][i]; out=run_case(SimulationService(detector=FixedDetector(.9)),case)
    assert out['B'].trajectory==out['C'].trajectory and all(r.metrics['invalid_frames']==0 for r in out.values())

def test_campaign_bundle(plan,monkeypatch,tmp_path):
    import trustguard.evaluation.benchmark as b
    import shutil
    fake=tmp_path/'root'; (fake/'configs/can').mkdir(parents=True); (fake/'data/raw/j08').mkdir(parents=True); (fake/'docs/j02').mkdir(parents=True)
    for rel in ('configs/can/trustguard.dbc','docs/j02/requirements.csv'):
        shutil.copyfile(ROOT/rel,fake/rel)
    (fake/'data/raw/j08/trajectory_groups.json').write_text('[]')
    monkeypatch.setattr(b,'ROOT',fake); monkeypatch.setattr(b,'build_plan',lambda *a:([plan[0][1]],[]))
    out=tmp_path/'out'; svc=SimulationService(network_factory=MemoryNetwork,detector=FixedDetector(.9)); s=b.campaign(svc,CFG,out,progress=lambda _:None)
    assert s['simulation_count']==3 and verify(out)==s
    with pytest.raises(FileExistsError): b.campaign(svc,CFG,out,progress=lambda _:None)
    (out/'runs.csv').write_text('tampered')
    with pytest.raises(ValueError,match='checksum'): verify(out)

def test_collision_diagnostics(plan):
    c=plan[0][1]; r=run_case(SimulationService(network_factory=MemoryNetwork,detector=FixedDetector(.9)),c)['B']; row,_=evaluate(c,r)
    assert row['collision'] and row['last_state'] and row['last_reasons'] and row['last_source']
