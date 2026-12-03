"""J12: offline, paired validation of isolated software simulations. No control changes."""
from dataclasses import dataclass, replace, asdict
from collections import Counter
from pathlib import Path
import hashlib, json, shutil, tempfile, statistics
import xml.etree.ElementTree as ET
from trustguard.dataset.generation import make_plan, KINDS
from trustguard.fault_injection.scenarios import FaultScenario
from trustguard.safety.closed_loop import run_supervised, metrics
from trustguard.system.service import ROOT, SimulationService, SimulationRequest, RunResult, check_run, sha256
from trustguard.system.export import dump, write_csv, versions

MODES=('A','B','C')
@dataclass(frozen=True)
class Case:
    name: str
    cohort: str
    kind: str
    group: str
    variant: str
    scenario: FaultScenario
    no_closing_control: bool

def signature(base):
    # exclude arbitrary name, not physical parameters or random seed
    base=json.loads(json.dumps(base)); base['dynamics'].pop('name',None)
    return hashlib.sha256(json.dumps(base,sort_keys=True).encode()).hexdigest()

def build_plan(config, root=ROOT):
    if set(config)!={'seed','split_seed','groups_per_kind'} or type(config['groups_per_kind']) is not int or not 1<=config['groups_per_kind']<=3: raise ValueError('invalid benchmark configuration')
    # A new independent seed range, no reuse of the J08 plan's seed interval.
    training=json.loads((root/'data/raw/j08/trajectory_groups.json').read_text(encoding='utf-8-sig'))
    used_seeds={x['base']['seed'] for x in training}; used_signatures={signature(x['base']) for x in training}
    candidates=make_plan(config['seed'],20,config['split_seed'])
    if any(g.base['seed'] in used_seeds or signature(g.base) in used_signatures for g in candidates): raise ValueError('benchmark overlaps J08 data generation')
    cases=[]; metadata=[]
    for path in sorted((root/'scenarios/j07').glob('*.json')):
        sc=FaultScenario.load(path); kind=path.stem[3:]; cases.append(Case(path.stem,'regression',kind,path.stem,'perturbed' if sc.events else 'reference',sc,path.stem=='11_no_closing_control'))
        metadata.append(dict(case=path.stem,cohort='regression',scenario_sha256=sha256(path)))
    for i,kind in enumerate(KINDS):
        pool=[g for g in candidates if g.kind==kind and g.split=='test']
        # The three candidate test groups have different motion modes. Rotate selection.
        pool=sorted(pool,key=lambda g:g.mode); pool=pool[i%3:]+pool[:i%3]
        for g in pool[:config['groups_per_kind']]:
            sc=g.scenario(); group='j12_'+g.group_id
            for variant,events in [('reference',()),('perturbed',sc.events)]:
                name=group+'_'+variant
                cases.append(Case(name,'fresh',kind,group,variant,replace(sc,name=name,events=events),g.mode=='no_closing'))
                metadata.append(dict(case=name,cohort='fresh',variant=variant,group=group,kind=kind,motion=g.mode,base=g.base,events=[asdict(e) for e in events],base_signature=signature(g.base)))
    if len({c.name for c in cases})!=len(cases): raise ValueError('duplicate case')
    return cases,metadata

def run_case(service,case):
    if case.cohort=='regression': return service.run(SimulationRequest(case.name))
    detector=service._model(); out={}
    for m in MODES:
        raw=run_supervised(case.scenario,m,detector if m=='C' else None,service.network_factory)
        rows,log,trace,_=raw; tele=check_run(*raw,m)
        out[m]=RunResult(case.name,m,tuple(rows),tuple(log),tuple(trace),tele,metrics(raw),'generated')
    service._model()
    if out['B'].trajectory!=out['C'].trajectory or [d['authorized_brake_pct'] for d in out['B'].decisions]!=[d['authorized_brake_pct'] for d in out['C'].decisions]: raise RuntimeError('B/C physical independence violation')
    return out

def alarm(row, mode):
    if mode=='A': return row['fusion_status']!='NORMAL' or bool(row['network_events'])
    return row['supervisor_state']!='NORMAL'

def ratio(n,d): return n/d if d else None

def evaluate(case,result):
    log=result.decisions; m=result.mode; phy=result.trajectory
    # Configured exposure is NOT a verified fault observability label. Exclude post-event recovery.
    first=min((e.start_tick for e in case.scenario.events),default=None)
    eligible=[r for r in log if r['exposure'] or first is None or r['tick']<first]
    tp=sum(bool(r['exposure']) and alarm(r,m) for r in eligible); fn=sum(bool(r['exposure']) and not alarm(r,m) for r in eligible)
    fp=sum(not r['exposure'] and alarm(r,m) for r in eligible); tn=sum(not r['exposure'] and not alarm(r,m) for r in eligible)
    # Group contiguous observed exposure cycles; truncated episodes counted separately.
    episodes=[]; active=[]
    for r in log:
        if r['exposure']: active.append(r)
        elif active: episodes.append(active); active=[]
    if active: episodes.append(active)
    ep=[]
    for e in episodes:
        hit=next((r for r in e if alarm(r,m)),None)
        end=e[-1]['tick']; truncated=end==log[-1]['tick'] and any(x.end_tick>end+1 for x in case.scenario.events if x.active(end))
        ep.append(dict(case=case.name,cohort=case.cohort,kind=case.kind,mode=m,start_tick=e[0]['tick'],end_tick=end,detected=hit is not None,delay_ms=(hit['tick']-e[0]['tick'])*100 if hit else None,truncated=truncated,alert_at_onset=bool(hit and hit['tick']==e[0]['tick'])))
    # Conservative proxy only on predefined non-closing controls; check ground truth at each decision.
    false_proxy=sum(r['applied_brake_pct']>0 and r['target_speed_kmh']>=r['ego_speed_kmh'] and r['true_gap_m']>0 for r in phy[:-1]) if case.no_closing_control else None
    last=log[-1]; initial=phy[0]
    initial_infeasible=initial['target_speed_kmh']==0 and initial['true_gap_m']<(initial['ego_speed_kmh']/3.6)**2/12
    row=dict(last_state=last['supervisor_state'],last_source=last['source'],last_reasons=last['reasons'],first_brake_s=result.metrics['first_brake_s'],unavailable_cycles=result.metrics['unavailable_cycles'],initial_stationary_short_gap=initial_infeasible,case=case.name,cohort=case.cohort,kind=case.kind,group=case.group,variant=case.variant,mode=m,collision=result.metrics['collision'],min_gap_m=result.metrics['min_gap_m'],impact_speed_kmh=result.metrics['impact_ego_speed_kmh'],brake_cycles=result.metrics['brake_cycles'],cycles=len(log),frames=result.metrics['frames'],false_brake_proxy_cycles=false_proxy,control=case.no_closing_control,tp=tp,fp=fp,tn=tn,fn=fn,ai_alert_cycles=result.metrics['ai_alert_cycles'],episodes=len(ep),detected_episodes=sum(e['detected'] for e in ep),not_reached=bool(case.scenario.events and not ep))
    return row,ep

def aggregate(rows,episodes):
    out={}
    for cohort in ('regression','fresh','all'):
        out[cohort]={}
        for m in MODES:
            a=[r for r in rows if r['mode']==m and (cohort=='all' or r['cohort']==cohort)]
            e=[r for r in episodes if r['mode']==m and (cohort=='all' or r['cohort']==cohort)]
            counts={k:sum(r[k] for r in a) for k in ('tp','fp','tn','fn','cycles','frames','ai_alert_cycles','not_reached')}; tp,fp,tn,fn=(counts[k] for k in ('tp','fp','tn','fn'))
            controls=[r for r in a if r['control']]; delays=[r['delay_ms'] for r in e if r['detected']]
            collisions=sum(r['collision'] for r in a)
            out[cohort][m]=dict(**counts,simulations=len(a),collisions=collisions,collision_rate=ratio(collisions,len(a)),precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),f1=ratio(2*tp,2*tp+fp+fn),fpr=ratio(fp,fp+tn),episodes=len(e),detected_episodes=len(delays),truncated_episodes=sum(r['truncated'] for r in e),median_alert_delay_ms=statistics.median(delays) if delays else None,control_runs=len(controls),control_runs_with_proxy_braking=sum(r['false_brake_proxy_cycles']>0 for r in controls),false_brake_proxy_cycles=sum(r['false_brake_proxy_cycles'] for r in controls))
    return out

# Match actual pytest test names in the J01-J12 archive; passing tests are evidence, not certification.
EVIDENCE={'TC-01':('test_tc01_persistent_disagreement',),'TC-02':('test_tc02_age','test_tc02_stale'),'TC-03':('test_disagreement_abstention','test_tc01_persistent_disagreement'),'TC-04':('test_tc04_single_source','test_camera_fallback'),'TC-05':('test_tc05_both_missing',),'TC-06':('test_tc06_local_gate','test_gate_rejects','test_ai_only_advisory','test_ai_does_not_veto_brake'),'TC-07':('test_tc07_recovery','test_no_recovery_during_danger'),'TC-08':('test_tc08_ttc',),'TC-09':('test_tc09_anomaly','test_tc09_sequence_event'),'TC-10':('test_low_quality','test_feature_allowlist'),'TC-11':('test_j12_comparison',),'TC-12':('test_export_disjoint','test_causality','test_extra_forbidden','test_metrics'),'TC-13':('test_integrated_scenario',)}
def requirement_evidence(root,junit=None):
    import csv
    cases=[]
    if junit is not None:
        for t in ET.parse(junit).iter('testcase'):
            cases.append((t.attrib['name'].split('[')[0],not any(t.find(k) is not None for k in ('failure','error','skipped'))))
    result=[]
    with (root/'docs/j02/requirements.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            expected=EVIDENCE[r['test']]; matches=[[ok for n,ok in cases if n==e] for e in expected]
            status='TEST_EVIDENCE_PASSED' if all(x and all(x) for x in matches) else 'EVIDENCE_INCOMPLETE'
            result.append(dict(requirement=r['id'],test=r['test'],criterion=r['critere'],evidence=';'.join(expected),status=status,scope='software tests only; not full requirement satisfaction'))
    return result

def verify(folder):
    folder=Path(folder); checks=json.loads((folder/'checksums.json').read_text(encoding='utf-8'))
    expected={'summary.json','runs.csv','episodes.csv','plan.json','requirements.csv','paired.csv'}
    if set(checks)!=expected or {p.name for p in folder.iterdir()}!=expected|{'checksums.json'}: raise ValueError('inventory mismatch')
    if any(not (folder/n).is_file() or (folder/n).is_symlink() or sha256(folder/n)!=h for n,h in checks.items()): raise ValueError('checksum mismatch')
    s=json.loads((folder/'summary.json').read_text(encoding='utf-8'))
    if s['schema']!=1: raise ValueError('schema mismatch')
    return s

def campaign(service,config,output,junit=None,progress=print):
    root=ROOT; output=Path(output); output.parent.mkdir(parents=True,exist_ok=True)
    if output.exists(): raise FileExistsError(output)
    cases,plan=build_plan(config,root); rows=[]; eps=[]; pairs=[]
    # The default J08 dataset is the provenance baseline. Refuse mismatched model metadata.
    card=service.model_path.parent/'model_card.json'; dataset_checks=root/'reports/test_results/J08/checksums.json'
    if not service._injected:
        mc=json.loads(card.read_text(encoding='utf-8'))
        if mc.get('dataset_checksums_sha256')!=sha256(dataset_checks): raise ValueError('model does not match default J08 dataset checksums')
    dataset_hash=sha256(dataset_checks) if dataset_checks.is_file() else None
    provenance={p.relative_to(root).as_posix():sha256(p) for p in sorted((root/'src/trustguard').rglob('*.py'))}
    for rel in ['configs/can/trustguard.dbc','data/raw/j08/trajectory_groups.json','docs/j02/requirements.csv',*[p.relative_to(root).as_posix() for p in sorted((root/'scenarios/j05').glob('*.json'))],*[p.relative_to(root).as_posix() for p in sorted((root/'scenarios/j07').glob('*.json'))]]: provenance[rel]=sha256(root/rel)
    if junit is not None: junit_hash=sha256(junit)
    else: junit_hash=None
    stage=Path(tempfile.mkdtemp(prefix='.j12-',dir=output.parent))
    try:
        for i,case in enumerate(cases,1):
            runs=run_case(service,case); a,b,c=(runs[m] for m in MODES)
            pairs.append(dict(case=case.name,cohort=case.cohort,kind=case.kind,A_collision=a.metrics['collision'],B_collision=b.metrics['collision'],C_collision=c.metrics['collision'],avoided=bool(a.metrics['collision'] and not b.metrics['collision']),introduced=bool(not a.metrics['collision'] and b.metrics['collision']),BC_identical=b.trajectory==c.trajectory))
            for m,r in runs.items():
                row,ep=evaluate(case,r); rows.append(row); eps.extend(ep)
            progress(f'[CASE] {i}/{len(cases)} {case.name} | A/B/C collisions={int(a.metrics["collision"])}/{int(b.metrics["collision"])}/{int(c.metrics["collision"])}')
        if any(sha256(root/n)!=h for n,h in provenance.items()) or (dataset_hash is not None and sha256(dataset_checks)!=dataset_hash) or (junit is not None and sha256(junit)!=junit_hash): raise RuntimeError('inputs changed')
        req=requirement_evidence(root,junit)
        summary=dict(schema=1,backend=service.backend,versions=versions(),config=config,dataset_checksums_sha256=dataset_hash,model_sha256=service.model_sha256,junit_sha256=junit_hash,source_sha256=provenance,case_count=len(cases),simulation_count=len(rows),metrics=aggregate(rows,eps),paired={k:dict(avoided=sum(r['avoided'] for r in pairs if k=='all' or r['cohort']==k),introduced=sum(r['introduced'] for r in pairs if k=='all' or r['cohort']==k),BC_identical=sum(r['BC_identical'] for r in pairs if k=='all' or r['cohort']==k)) for k in ('regression','fresh','all')},requirement_evidence=dict(Counter(r['status'] for r in req)))
        dump(stage/'summary.json',summary); dump(stage/'plan.json',plan)
        write_csv(stage/'runs.csv',rows); write_csv(stage/'episodes.csv',eps); write_csv(stage/'requirements.csv',req); write_csv(stage/'paired.csv',pairs)
        dump(stage/'checksums.json',{p.name:sha256(p) for p in stage.iterdir()}); verify(stage)
        if output.exists(): raise FileExistsError(output)
        stage.rename(output)
    except BaseException:
        shutil.rmtree(stage,ignore_errors=True); raise
    progress(f'[PASS] {len(rows)} simulations | {output}'); return summary
