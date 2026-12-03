import pytest
from trustguard.evaluation.release_check import check_counts,check_safety,check_browser,ROOT

def stats(n): return dict(total=n,passed=n,failures=0,errors=0,skipped=0)
def sample(): return dict(status='EVIDENCE_COMPLETE_FOR_REVIEW',safety_conclusion='NOT_DEMONSTRATED_FOR_REAL_VEHICLE',backend='python-can VirtualBus',requirements=13,selected_test_evidence_passed=13,simulation_count=141,open_risks=[{'status':'OPEN'} for _ in range(8)],latest_tests=stats(537))
def test_j15_counts(): check_counts(stats(547),547)
@pytest.mark.parametrize('key',['failures','errors','skipped','passed','total'])
def test_j15_bad_counts(key):
    s=stats(547); s[key]+=1
    with pytest.raises(ValueError): check_counts(s,547)
def test_j15_safety(): check_safety(sample())
def test_j15_incomplete():
    s=sample(); s['status']='EVIDENCE_INCOMPLETE'
    with pytest.raises(ValueError): check_safety(s)
def test_j15_browser():
    check_browser(True)
    with pytest.raises(ValueError): check_browser(False)
def test_j15_docs():
    assert all((ROOT/p).is_file() for p in ['docs/j15/README_final.md','docs/j15/release_notes.md','docs/j15/demo_and_jury.md','.github/workflows/ci.yml'])
