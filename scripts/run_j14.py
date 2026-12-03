"""Generate a versioned documentary evidence snapshot from existing results."""
import argparse
from pathlib import Path
from trustguard.evaluation.safety_case import ROOT,build,verify

def main():
    p=argparse.ArgumentParser(); p.add_argument('--benchmark',default='J12_final'); p.add_argument('--j12-junit',type=Path,default=ROOT/'reports/test_results/J12_pytest.xml'); p.add_argument('--junit',type=Path,default=ROOT/'reports/test_results/J14_pytest.xml'); p.add_argument('--run-name',default='J14_final'); p.add_argument('--verify',action='store_true'); a=p.parse_args()
    for n in (a.benchmark,a.run_name):
        if not n or not all(c.isascii() and (c.isalnum() or c in '_-') for c in n): p.error('invalid report name')
    folder=ROOT/'reports/test_results'/a.run_name
    if a.verify:
        s=verify(folder); print('[PASS] J14 report inventory and checksums verified | '+s['status'],flush=True); return
    s=build(ROOT,ROOT/'reports/test_results'/a.benchmark,a.j12_junit,a.junit,folder)
    print('[PASS] J14 report generated | '+s['status'],flush=True)
    print(f"[EVIDENCE] {s['selected_test_evidence_passed']}/{s['requirements']} selected requirement tests | {s['simulation_count']} benchmark simulations",flush=True)
    print('[SAFETY] '+s['safety_conclusion'],flush=True)
if __name__=='__main__': main()
