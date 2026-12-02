"""Compare J05 direct calls with J06 VirtualBus for the same eight scenarios."""
import csv
import json
from pathlib import Path
from trustguard.adas.scenarios import AEBScenario, run_closed_loop, summarize
from trustguard.communication.ecus import run_can_loop

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/test_results/J06'

def write_csv(path,rows):
    fields=list(dict.fromkeys(key for r in rows for key in r))
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)

def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    OUT.mkdir(parents=True,exist_ok=True)
    files=sorted((ROOT/'scenarios/j05').glob('*.json'))
    if len(files)!=8: raise SystemExit('Expected eight J05 scenarios')
    results=[]
    print('[J06] Closed-loop CAN transport | period=100 ms | virtual only',flush=True)
    for path in files:
        print('[RUN]',path.name,flush=True)
        sc=AEBScenario.load(path)
        direct=run_closed_loop(sc); rows,trace,invalid=run_can_loop(sc)
        a,b=summarize(direct),summarize(rows)
        cycles=sum(r['interval_s']>0 for r in rows)
        item=dict(scenario=path.stem,direct=a,can=b,cycles=cycles,frames=len(trace),expected_frames=4*cycles,invalid_frames=len(invalid),network_event_cycles=sum(bool(r['network_events']) for r in rows),same_collision=a['collision']==b['collision'],min_gap_delta_m=b['min_gap_m']-a['min_gap_m'])
        results.append(item)
        write_csv(OUT/(path.stem+'_can_trace.csv'),trace); write_csv(OUT/(path.stem+'_trajectory.csv'),rows)
        (OUT/(path.stem+'.json')).write_text(json.dumps(item,indent=2,allow_nan=False),encoding='utf-8')
        fig,axes=plt.subplots(2,1,figsize=(9,6),sharex=True)
        for label,data in [('J05 direct',direct),('J06 CAN',rows)]:
            t=[r['time_s'] for r in data]; axes[0].plot(t,[r['true_gap_m'] for r in data],label=label); axes[1].plot(t,[r['ego_speed_kmh'] for r in data],label=label)
        axes[0].set_ylabel('Gap (m)'); axes[1].set_ylabel('Ego speed (km/h)'); axes[1].set_xlabel('Simulation time (s)')
        for ax in axes: ax.legend(); ax.grid(alpha=.25)
        fig.tight_layout(); fig.savefig(OUT/(path.stem+'.png'),dpi=130); plt.close(fig)
        print(f"[RESULT] frames={len(trace)}/{4*cycles} | collision direct={a['collision']} CAN={b['collision']} | gap delta={item['min_gap_delta_m']:.4f} m | events={item['network_event_cycles']}",flush=True)
    (OUT/'summary.json').write_text(json.dumps(results,indent=2,allow_nan=False),encoding='utf-8')
    ok=all(r['frames']==r['expected_frames'] and not r['invalid_frames'] and not r['network_event_cycles'] and r['same_collision'] for r in results)
    print('[PASS] 8 CAN scenarios completed.' if ok else '[FAIL] inspect summary.json; transport or collision outcome differs',flush=True)
    return 0 if ok else 1

if __name__=='__main__': raise SystemExit(main())
