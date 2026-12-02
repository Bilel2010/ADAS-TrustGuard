"""Generate paired experiments, separate observable records from labels and truth."""
import csv,json
from pathlib import Path
from trustguard.fault_injection.scenarios import FaultScenario,run_fault_loop,metrics
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/test_results/J07'

def csv_file(path,rows):
    keys=list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys); w.writeheader(); w.writerows(rows)

def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    OUT.mkdir(parents=True,exist_ok=True)
    summary=[]
    paths=sorted((ROOT/'scenarios/j07').glob('*.json'))
    if len(paths)!=11: raise SystemExit('Expected 11 scenarios')
    print('[J07] Isolated synthetic anomaly campaign',flush=True)
    for path in paths:
        print('[RUN]',path.name,flush=True)
        sc=FaultScenario.load(path); pair={}; results={}
        for label,enabled in [('reference',False),('perturbed',True)]:
            result=run_fault_loop(sc,enabled); results[label]=result; pair[label]=metrics(result)
            for suffix,rows in zip(('truth','observations','labels','can_trace'),result[:4]):
                csv_file(OUT/f'{path.stem}_{label}_{suffix}.csv',rows)
        item=dict(scenario=path.stem,**pair); summary.append(item)
        (OUT/f'{path.stem}.json').write_text(json.dumps(item,indent=2,allow_nan=False),encoding='utf-8')
        fig,axes=plt.subplots(3,1,figsize=(9,7),sharex=True)
        for mode,result in results.items():
            truth,obs,labels,_,_=result
            axes[0].plot([r['time_s'] for r in truth],[r['true_gap_m'] for r in truth],label=mode)
            axes[1].step([r['time_s'] for r in obs],[r['applied_brake_pct'] for r in obs],where='post',label=mode)
            axes[2].step([r['time_s'] for r in obs],[r['network_event_count'] for r in obs],where='post',label=mode)
        for event in sc.events:
            for ax in axes: ax.axvspan(event.start_tick*.1,event.end_tick*.1,alpha=.09,color='orange')
        for ax,y in zip(axes,['True gap (m)','Brake (%)','Network events']): ax.set_ylabel(y); ax.legend(); ax.grid(alpha=.2)
        axes[-1].set_xlabel('Simulation time (s)'); fig.suptitle(sc.name); fig.tight_layout(); fig.savefig(OUT/f'{path.stem}.png',dpi=130); plt.close(fig)
        a,b=pair['reference'],pair['perturbed']
        print(f"[RESULT] collision REF={a['collision']} PERT={b['collision']} | labels={b['labeled_cycles']} | network event cycles={b['network_event_cycles']} | frames={b['frames']}",flush=True)
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False),encoding='utf-8')
    ok=all(not i['reference']['invalid_frames'] and not i['perturbed']['invalid_frames'] and not i['reference']['network_event_cycles'] for i in summary)
    print('[PASS] 11 paired scenarios completed.' if ok else '[FAIL] unexpected invalid frame or reference event',flush=True)
    return 0 if ok else 1
if __name__=='__main__': raise SystemExit(main())
