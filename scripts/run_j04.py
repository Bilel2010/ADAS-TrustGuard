"""Export J04 CSV/JSON/PNG with missing observations left missing."""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from trustguard.sensors.scenarios import PerceptionScenario, run_perception

ROOT = Path(__file__).resolve().parents[1]


def metrics(rows, key):
    errors = [r[key]-r['true_gap_m'] for r in rows if r[key] is not None]
    n = len(errors)
    return dict(valid_count=n, coverage=n/len(rows), mae_m=sum(map(abs,errors))/n if n else None,
                rmse_m=math.sqrt(sum(e*e for e in errors)/n) if n else None)


def export(path, out):
    scenario = PerceptionScenario.load(path)
    rows = run_perception(scenario)
    out.mkdir(parents=True, exist_ok=True)
    stem = path.stem
    with (out/f'{stem}.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    summary = dict(scenario=scenario.name, seed=scenario.seed, samples=len(rows),
                   fusion_states=dict(Counter(r['fusion_status'] for r in rows)),
                   radar=metrics(rows,'radar_distance_m'), camera=metrics(rows,'camera_distance_m'),
                   fused=metrics(rows,'fused_distance_m'))
    # Matched subset prevents misleading comparison when fusion abstains.
    matched=[r for r in rows if r['fused_distance_m'] is not None]
    summary['matched_subset']={k:metrics(matched,k) for k in ('radar_distance_m','camera_distance_m','fused_distance_m')} if matched else None
    (out/f'{stem}.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    fig,ax=plt.subplots(3,1,figsize=(10,8),sharex=True,layout='constrained')
    t=[r['time_s'] for r in rows]
    def series(key): return [float('nan') if r[key] is None else r[key] for r in rows]
    for key,label in [('true_gap_m','Ground truth (evaluation only)'),('radar_distance_m','Radar'),('camera_distance_m','Camera'),('fused_distance_m','Fusion')]:
        ax[0].plot(t,series(key),label=label)
    ax[0].set_ylabel('Distance (m)'); ax[0].legend(loc='best',fontsize=8)
    ax[1].plot(t,series('radar_quality'),label='Radar'); ax[1].plot(t,series('camera_quality'),label='Camera'); ax[1].axhline(scenario.fusion.min_quality,ls='--',color='gray'); ax[1].set_ylabel('Declared quality'); ax[1].set_ylim(-.05,1.05); ax[1].legend()
    states=['NORMAL','SINGLE_SOURCE','INCONSISTENT','UNAVAILABLE']
    ax[2].scatter(t,[states.index(r['fusion_status']) for r in rows],s=12); ax[2].set_yticks(range(len(states)),states); ax[2].set_xlabel('Simulated time (s)')
    for a in ax: a.grid(alpha=.25)
    fig.suptitle(f'J04 | {scenario.name} | synthetic sensors'); fig.savefig(out/f'{stem}.png',dpi=140); plt.close(fig)
    mae=summary['fused']['mae_m']; desc='N/A' if mae is None else f'{mae:.4f} m'
    print(f"[RESULT] {stem}: samples={len(rows)} | states={summary['fusion_states']} | fusion coverage={summary['fused']['coverage']:.1%} | fusion MAE={desc}",flush=True)
    return summary


def main():
    p=argparse.ArgumentParser(); p.add_argument('--scenario',type=Path); p.add_argument('--output',type=Path,default=ROOT/'reports'/'test_results'/'J04'); a=p.parse_args()
    paths=[a.scenario] if a.scenario else sorted((ROOT/'scenarios'/'j04').glob('*.json'))
    if not paths: raise SystemExit('No J04 scenarios found')
    print('[J04] Virtual radar, camera and guarded fusion',flush=True)
    results=[]
    for path in paths:
        print('[RUN]',path.name,flush=True); results.append(export(path,a.output))
    (a.output/'summary.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(f'[PASS] {len(paths)} scenarios executed. Outputs: {a.output.resolve()}',flush=True)

if __name__=='__main__': main()
