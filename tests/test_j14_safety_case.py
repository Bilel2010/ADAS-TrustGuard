import json
from pathlib import Path
import pytest
from trustguard.evaluation.safety_case import (ROOT,digest,dump,rows,index,boolean,junit_stats,traceability,compare_pairs,verify_inventory,verify)

@pytest.mark.parametrize('value,expected',[('True',True),('False',False)])
def test_j14_boolean(value,expected): assert boolean(value) is expected

def test_j14_invalid_boolean():
    with pytest.raises(ValueError): boolean('false')

def test_j14_duplicate_ids():
    with pytest.raises(ValueError): index([{'id':'A'},{'id':'A'}],'id')

def test_j14_junit(tmp_path):
    p=tmp_path/'x.xml'; p.write_text('<testsuites><testsuite><testcase classname="test_j13_dashboard" name="a"/><testcase name="b"><failure/></testcase><testcase name="c"><skipped/></testcase><testcase name="d"><error/></testcase></testsuite></testsuites>')
    assert junit_stats(p)==dict(total=4,passed=1,failures=1,errors=1,skipped=1,j13_passed=1,j13_total=1)

def test_j14_empty_junit(tmp_path):
    p=tmp_path/'x.xml'; p.write_text('<testsuite/>')
    with pytest.raises(ValueError): junit_stats(p)

@pytest.fixture
def report_rows():
    return [dict(requirement=r['id'],test=r['test'],criterion=r['critere'],evidence='fixture',status='TEST_EVIDENCE_PASSED') for r in rows(ROOT/'docs/j02/requirements.csv')]

def test_j14_traceability(report_rows):
    result=traceability(ROOT,report_rows); assert len(result)==13 and all(r['safety_status']=='NOT_FULLY_DEMONSTRATED' for r in result)

def test_j14_incomplete_evidence(report_rows):
    report_rows[0]['status']='EVIDENCE_INCOMPLETE'; assert traceability(ROOT,report_rows)[0]['test_status']=='EVIDENCE_INCOMPLETE'

@pytest.mark.parametrize('key,value',[('test','TC-99'),('criterion','wrong'),('status','CERTIFIED')])
def test_j14_invalid_evidence(report_rows,key,value):
    report_rows[0][key]=value
    with pytest.raises(ValueError): traceability(ROOT,report_rows)

def test_j14_missing_requirement(report_rows):
    with pytest.raises(ValueError): traceability(ROOT,report_rows[:-1])

@pytest.fixture
def pair_fixture():
    pair=dict(case='x',cohort='fresh',A_collision='False',B_collision='True',C_collision='True',avoided='False',introduced='True',BC_identical='True')
    s=dict(case_count=1,simulation_count=3,metrics={},paired={})
    for cohort in ('all','fresh','regression'):
        n=int(cohort!='regression'); s['metrics'][cohort]={m:dict(collisions=n*int(m!='A'),simulations=n) for m in 'ABC'}; s['paired'][cohort]=dict(avoided=0,introduced=n,BC_identical=n)
    return s,[pair]

def test_j14_counterexample(pair_fixture): assert compare_pairs(*pair_fixture)==['x']

@pytest.mark.parametrize('key,value',[('introduced','False'),('B_collision','False'),('BC_identical','False')])
def test_j14_pair_mismatch(pair_fixture,key,value):
    s,p=pair_fixture; p[0][key]=value
    with pytest.raises(ValueError): compare_pairs(s,p)

def test_j14_pair_count(pair_fixture):
    s,p=pair_fixture; s['simulation_count']=6
    with pytest.raises(ValueError): compare_pairs(s,p)

@pytest.fixture
def folder(tmp_path):
    (tmp_path/'evidence.md').write_text('test'); dump(tmp_path/'checksums.json',{'evidence.md':digest(tmp_path/'evidence.md')}); return tmp_path

def test_j14_inventory(folder): assert verify_inventory(folder,{'evidence.md'})

def test_j14_tamper(folder):
    (folder/'evidence.md').write_text('changed')
    with pytest.raises(ValueError): verify_inventory(folder,{'evidence.md'})

def test_j14_extra_file(folder):
    (folder/'extra.txt').touch()
    with pytest.raises(ValueError): verify_inventory(folder,{'evidence.md'})

def test_j14_open_risks():
    r=rows(ROOT/'docs/j14/residual_risks.csv'); assert len(index(r,'id'))==8 and all(x['status']=='OPEN' for x in r)

def test_j14_docs():
    for n in ('safety_case.md','engineering_review.md','academic_report.md','user_manual.md'): assert (ROOT/'docs/j14'/n).stat().st_size>500
