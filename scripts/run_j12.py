"""J12 benchmark CLI: only isolated python-can VirtualBus, never physical CAN."""
import argparse,json
from pathlib import Path
from trustguard.system.service import ROOT,SimulationService,checked_name
from trustguard.evaluation.benchmark import campaign,verify

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--run-name',default='J12'); p.add_argument('--model-run',default='j09'); p.add_argument('--junit',type=Path); p.add_argument('--verify',action='store_true'); a=p.parse_args()
    out=ROOT/'reports/test_results'/checked_name(a.run_name)
    if a.verify: print('[PASS] Integrity verified:',verify(out)['simulation_count'],'simulations',flush=True); return
    cfg=json.loads((ROOT/'configs/benchmark/j12.json').read_text(encoding='utf-8'))
    print('[J12] Independent paired software benchmark | VirtualBus',flush=True)
    s=campaign(SimulationService(a.model_run),cfg,out,a.junit,lambda x:print(x,flush=True))
    for cohort,results in s['metrics'].items():
        print('[SUMMARY]',cohort,[(m,r['collisions'],r['simulations']) for m,r in results.items()],flush=True)
if __name__=='__main__':main()
