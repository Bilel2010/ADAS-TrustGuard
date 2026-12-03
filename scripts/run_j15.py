"""Preflight only: no Git push, tag or release is performed automatically."""
import argparse,json
from trustguard.evaluation.release_check import ROOT, build
from trustguard.system.service import checked_name

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--benchmark',default='J12_final'); p.add_argument('--safety',default='J14_final'); p.add_argument('--run-name',default='J15_final'); p.add_argument('--browser-reviewed',action='store_true'); a=p.parse_args()
    base=ROOT/'reports/test_results'
    out=base/checked_name(a.run_name)
    try:
        if out.exists(): raise ValueError('Report already exists; choose a new --run-name')
        s=build(ROOT,base/checked_name(a.benchmark),base/checked_name(a.safety),base/'J15_pytest.xml',a.browser_reviewed)
        out.mkdir(parents=True,exist_ok=False)
        with (out/'summary.json').open('x',encoding='utf-8') as f: json.dump(s,f,indent=2); f.write('\n')
    except (OSError,ValueError,KeyError) as exc:
        p.exit(1,f'[BLOCKED] {exc}\n')
    print('[PASS] '+s['status'],flush=True); print('[SAFETY] '+s['safety_conclusion'],flush=True)
if __name__=='__main__': main()
