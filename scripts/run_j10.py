"""Run J07 fixtures in modes A/B/C using the locally trained J09 artifact."""
import argparse, csv, hashlib, json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from trustguard.ai.detector import Detector
from trustguard.fault_injection.scenarios import FaultScenario
from trustguard.safety.closed_loop import run_supervised,metrics,MODES
from trustguard.communication.network import VirtualNetwork
ROOT=Path(__file__).resolve().parents[1]
def write_csv(path,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def campaign(root,model_path,out,network_factory=VirtualNetwork,backend='python-can VirtualBus'):
    detector=Detector.load(model_path)
    out.mkdir(parents=True,exist_ok=False); summary={'backend':backend,'model_sha256':hashlib.sha256(model_path.read_bytes()).hexdigest(),'scenarios':{}}
    for path in sorted((root/'scenarios/j07').glob('*.json')):
        sc=FaultScenario.load(path); print('[RUN]',sc.name,flush=True); runs={}; data={}
        for mode in MODES:
            result=run_supervised(sc,mode,detector,network_factory); rows,log,trace,invalid=result
            runs[mode]=metrics(result); data[mode]=rows
            if invalid or runs[mode]['ai_unavailable_cycles']: raise RuntimeError('invalid CAN frames or failed AI inference')
            write_csv(out/f'{sc.name}_{mode}_decisions.csv',log); write_csv(out/f'{sc.name}_{mode}_trajectory.csv',rows)
        summary['scenarios'][sc.name]=runs
        fig,axes=plt.subplots(2,1,figsize=(9,6),sharex=True)
        for mode in MODES:
            rows=data[mode]; axes[0].plot([r['time_s'] for r in rows],[r['true_gap_m'] for r in rows],label=mode)
            axes[1].step([r['time_s'] for r in rows],[r['applied_brake_pct'] if r['applied_brake_pct'] is not None else float('nan') for r in rows],where='post',label=mode)
        axes[0].set_ylabel('True gap (m)'); axes[1].set_ylabel('Brake (%)'); axes[1].set_xlabel('Simulated time (s)'); axes[0].legend(); axes[1].legend(); fig.suptitle(sc.name+' | '+backend); fig.tight_layout(); fig.savefig(out/f'{sc.name}.png',dpi=130); plt.close(fig)
        print('[RESULT]', ' | '.join(f'{m}: collision={runs[m]["collision"]}, min_gap={runs[m]["min_gap_m"]:.3f}, AI alerts={runs[m]["ai_alert_cycles"]}' for m in MODES),flush=True)
    summary['totals']={m:{'collisions':sum(s[m]['collision'] for s in summary['scenarios'].values()),'ai_alert_cycles':sum(s[m]['ai_alert_cycles'] for s in summary['scenarios'].values())} for m in MODES}
    (out/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False),encoding='utf-8'); print('[PASS]',len(summary['scenarios'])*3,'simulations completed',summary['totals'],flush=True); return summary
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--model-run',default='j09'); p.add_argument('--run-name',default='J10'); a=p.parse_args()
    for s in (a.model_run,a.run_name):
        if not s or not s.replace('_','').replace('-','').isalnum(): p.error('invalid run name')
    campaign(ROOT,ROOT/'models'/a.model_run/'isolation_forest.joblib',ROOT/'reports/test_results'/a.run_name)
