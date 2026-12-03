"""J14: evidence consolidation, not a vehicle safety approval."""
import csv
import hashlib
import json
import shutil
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parents[3]
EXPECTED={'summary.json','runs.csv','episodes.csv','plan.json','requirements.csv','paired.csv'}

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def rows(p):
    with Path(p).open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def write_rows(p, data):
    with Path(p).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0])); w.writeheader(); w.writerows(data)
def dump(p,data): Path(p).write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
def index(data,key):
    result={r[key]:r for r in data}
    if len(result)!=len(data): raise ValueError('duplicate '+key)
    return result

def verify_inventory(folder,expected):
    folder=Path(folder); checks=load(folder/'checksums.json')
    if set(checks)!=expected or {p.name for p in folder.iterdir()}!=expected|{'checksums.json'}: raise ValueError('inventory mismatch')
    for n,h in checks.items():
        p=folder/n
        if not p.is_file() or p.is_symlink() or digest(p)!=h: raise ValueError('checksum mismatch: '+n)
    return checks

def junit_stats(path):
    tests=list(ET.parse(path).iter('testcase'))
    if not tests: raise ValueError('empty JUnit report')
    def status(t):
        return next((k for k in ('failure','error','skipped') if t.find(k) is not None),'passed')
    counts=Counter(status(t) for t in tests)
    j13=[t for t in tests if 'test_j13_dashboard' in t.attrib.get('classname','')]
    return dict(total=len(tests),passed=counts['passed'],failures=counts['failure'],errors=counts['error'],skipped=counts['skipped'],j13_passed=sum(status(t)=='passed' for t in j13),j13_total=len(j13))

def boolean(value):
    if value not in ('True','False'): raise ValueError('invalid boolean')
    return value=='True'

def compare_pairs(summary,pairs):
    ids=index(pairs,'case')
    if len(ids)!=summary['case_count'] or summary['simulation_count']!=3*len(ids): raise ValueError('case count mismatch')
    for cohort in ('all','regression','fresh'):
        subset=[p for p in pairs if cohort=='all' or p['cohort']==cohort]
        for m in 'ABC':
            n=sum(boolean(p[m+'_collision']) for p in subset)
            metrics=summary['metrics'][cohort][m]
            if n!=metrics['collisions'] or len(subset)!=metrics['simulations']: raise ValueError('collision summary mismatch')
        for p in subset:
            a,b,c=(boolean(p[m+'_collision']) for m in 'ABC')
            if boolean(p['avoided'])!=(a and not b) or boolean(p['introduced'])!=(not a and b) or (boolean(p['BC_identical']) and b!=c): raise ValueError('paired mismatch')
        counts={k:sum(boolean(p[k]) for p in subset) for k in ('avoided','introduced','BC_identical')}
        if counts!=summary['paired'][cohort]: raise ValueError('paired summary mismatch')
    return [p['case'] for p in pairs if boolean(p['introduced'])]

def traceability(root,report_rows):
    requirements=index(rows(root/'docs/j02/requirements.csv'),'id')
    goals=index(rows(root/'docs/j02/goals.csv'),'id')
    ev=index(report_rows,'requirement')
    if set(requirements)!=set(ev): raise ValueError('requirement inventory mismatch')
    result=[]
    for rid,r in requirements.items():
        e=ev[rid]
        if e['test']!=r['test'] or e['criterion']!=r['critere'] or not set(r['goals'].split(';'))<=set(goals): raise ValueError('traceability mismatch: '+rid)
        if e['status'] not in ('TEST_EVIDENCE_PASSED','EVIDENCE_INCOMPLETE'): raise ValueError('unknown evidence status')
        result.append(dict(requirement=rid,goals=r['goals'],module=r['module'],criterion=r['critere'],test=r['test'],evidence=e['evidence'],test_status=e['status'],safety_status='NOT_FULLY_DEMONSTRATED'))
    return result

def build(root,benchmark,j12_junit,j14_junit,output):
    root=Path(root).resolve(); benchmark=Path(benchmark); output=Path(output)
    if output.exists(): raise FileExistsError(output)
    verify_inventory(benchmark,EXPECTED)
    s=load(benchmark/'summary.json')
    if s['schema']!=1: raise ValueError('unsupported J12 schema')
    if digest(j12_junit)!=s['junit_sha256']: raise ValueError('J12 JUnit hash mismatch')
    old=junit_stats(j12_junit); latest=junit_stats(j14_junit)
    for n,h in s['source_sha256'].items():
        p=(root/n).resolve()
        if not p.is_relative_to(root) or not p.is_file() or digest(p)!=h: raise ValueError('J12 source changed: '+n)
    introduced=compare_pairs(s,rows(benchmark/'paired.csv'))
    matrix=traceability(root,rows(benchmark/'requirements.csv'))
    # Reuse the exact J12 test mapping to verify statuses against the hashed JUnit.
    from trustguard.evaluation.benchmark import requirement_evidence
    if requirement_evidence(root,j12_junit)!=rows(benchmark/'requirements.csv'): raise ValueError('J12 evidence inconsistent with JUnit')
    count=sum(r['test_status']=='TEST_EVIDENCE_PASSED' for r in matrix)
    if s['requirement_evidence']!=dict(Counter(r['test_status'] for r in matrix)): raise ValueError('evidence summary mismatch')
    ready=(s['backend']=='python-can VirtualBus' and s['case_count']==47 and old['passed']==487 and old['total']==487 and latest['passed']==latest['total'] and latest['total']>=515 and latest['j13_passed']==latest['j13_total']==28 and count==len(matrix))
    result=dict(schema='J14-v1',status='EVIDENCE_COMPLETE_FOR_REVIEW' if ready else 'EVIDENCE_INCOMPLETE',safety_conclusion='NOT_DEMONSTRATED_FOR_REAL_VEHICLE',browser_acceptance='MANUAL_REVIEW_REQUIRED',backend=s['backend'],j12_tests=old,latest_tests=latest,requirements=len(matrix),selected_test_evidence_passed=count,case_count=s['case_count'],simulation_count=s['simulation_count'],metrics=s['metrics'],paired=s['paired'],introduced_cases=introduced,inputs={'benchmark_checksums_sha256':digest(benchmark/'checksums.json'),'j12_junit_sha256':digest(j12_junit),'latest_junit_sha256':digest(j14_junit)},open_risks=rows(root/'docs/j14/residual_risks.csv'))
    output.parent.mkdir(parents=True,exist_ok=True); stage=Path(tempfile.mkdtemp(prefix='.j14-',dir=output.parent))
    try:
        dump(stage/'summary.json',result); write_rows(stage/'traceability.csv',matrix); write_rows(stage/'residual_risks.csv',result['open_risks'])
        lines=['# Safety Case — evidence snapshot','',f"Evidence status: **{result['status']}**. Browser acceptance requires manual review.",'','Safety conclusion: **NOT_DEMONSTRATED_FOR_REAL_VEHICLE**.','',f"Selected requirement evidence: {count}/{len(matrix)}. J12 simulations: {s['simulation_count']}.",'','| Cohort | A collisions | B collisions | C collisions |','|---|---:|---:|---:|']
        for cohort in ('regression','fresh','all'): lines.append('| '+cohort+' | '+' | '.join(str(s['metrics'][cohort][m]['collisions']) for m in 'ABC')+' |')
        lines+=['','Introduced collisions: '+(', '.join(introduced) or 'none in this campaign')+'.','','All residual risks remain open. See traceability.csv and residual_risks.csv. Selected tests do not prove full requirement satisfaction.']
        (stage/'evidence.md').write_text('\n'.join(lines)+'\n',encoding='utf-8'); dump(stage/'checksums.json',{p.name:digest(p) for p in stage.iterdir()}); verify(stage)
        if output.exists(): raise FileExistsError(output)
        stage.rename(output)
    except BaseException:
        shutil.rmtree(stage,ignore_errors=True); raise
    return result

def verify(folder):
    verify_inventory(folder,{'summary.json','traceability.csv','residual_risks.csv','evidence.md'})
    s=load(Path(folder)/'summary.json')
    if s['schema']!='J14-v1' or s['safety_conclusion']!='NOT_DEMONSTRATED_FOR_REAL_VEHICLE': raise ValueError('invalid safety conclusion')
    return s
