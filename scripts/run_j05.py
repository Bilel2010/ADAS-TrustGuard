"""Execute paired J05 scenarios and export CSV/JSON/PNG evidence."""
import argparse,csv,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from trustguard.adas.scenarios import AEBScenario,run_closed_loop,summarize

ROOT=Path(__file__).resolve().parents[1]

def export(path,out):
    scenario=AEBScenario.load(path); out.mkdir(parents=True,exist_ok=True)
    variants={key:run_closed_loop(scenario,enabled) for key,enabled in [('without_aeb',False),('with_aeb',True)]}
    summary={'scenario':scenario.dynamics.name,'seed':scenario.seed,**{k:summarize(v) for k,v in variants.items()}}
    for key,rows in variants.items():
        with (out/f'{path.stem}_{key}.csv').open('w',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    (out/f'{path.stem}.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    fig,ax=plt.subplots(3,1,figsize=(10,8),sharex=True,layout='constrained')
    for key,rows in variants.items():
        t=[r['time_s'] for r in rows]
        ax[0].plot(t,[r['true_gap_m'] for r in rows],label=key)
        ax[1].plot(t,[r['ego_speed_kmh'] for r in rows],label=key)
        ax[2].step(t,[r['applied_brake_pct'] if r['applied_brake_pct'] is not None else rows[-2]['applied_brake_pct'] for r in rows],where='post',label=key)
    for a,label in zip(ax,['True gap (m)','Ego speed (km/h)','Applied brake (%)']):
        a.set_ylabel(label); a.grid(alpha=.25); a.legend(loc='best')
    ax[2].set_xlabel('Simulation time (s)'); fig.suptitle('J05 | '+scenario.dynamics.name); fig.savefig(out/f'{path.stem}.png',dpi=140); plt.close(fig)
    a,b=summary['without_aeb'],summary['with_aeb']
    print(f"[RESULT] {path.stem}: collision OFF={a['collision']} ON={b['collision']} | ON min_gap={b['min_gap_m']:.3f} m | first_brake={b['first_brake_s']} s | brake_cycles={b['brake_cycles']}",flush=True)
    return summary

def main():
    p=argparse.ArgumentParser(); p.add_argument('--scenario',type=Path); p.add_argument('--output',type=Path,default=ROOT/'reports'/'test_results'/'J05'); a=p.parse_args()
    paths=[a.scenario] if a.scenario else sorted((ROOT/'scenarios'/'j05').glob('*.json'))
    if not paths: raise SystemExit('No J05 scenarios')
    print('[J05] Paired closed-loop baseline AEB | dt=0.1 s',flush=True)
    results=[]
    for path in paths:
        print('[RUN]',path.name,flush=True); results.append(export(path,a.output))
    (a.output/'summary.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(f'[PASS] {len(paths)} paired scenarios executed. Outputs: {a.output.resolve()}',flush=True)

if __name__=='__main__': main()
