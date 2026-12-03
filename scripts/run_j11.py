"""J11 application CLI. All simulations use isolated python-can VirtualBus."""
import argparse
from pathlib import Path
from trustguard.system.service import SimulationService, checked_name, ROOT
from trustguard.system.export import campaign, verify_bundle


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--scenario',action='append',help='repeat to select several; default all')
    p.add_argument('--mode',choices=['A','B','C'],action='append',help='repeat to select several; default A/B/C')
    p.add_argument('--model-run',default='j09')
    p.add_argument('--run-name',default='J11')
    group=p.add_mutually_exclusive_group(); group.add_argument('--list',action='store_true'); group.add_argument('--verify',action='store_true')
    a=p.parse_args(); service=SimulationService(a.model_run)
    output=ROOT/'reports/test_results'/checked_name(a.run_name)
    if a.list:
        print('\n'.join(service.catalog())); return
    if a.verify:
        summary=verify_bundle(output); print('[PASS] Report inventory and checksums verified:',summary['totals']); return
    print('[J11] Integrated simulation service | virtual only',flush=True)
    campaign(service,a.scenario or service.catalog(),a.mode or ('A','B','C'),output,progress=lambda s:print(s,flush=True))

if __name__=='__main__': main()
