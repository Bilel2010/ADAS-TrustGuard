"""Generate CSV, JSON and PNG reports for J03 scenarios (headless)."""
import argparse
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from trustguard.simulation.scenarios import Scenario, run_scenario

ROOT = Path(__file__).resolve().parents[1]


def export(path, out):
    scenario = Scenario.load(path)
    samples = run_scenario(scenario)
    rows = [s.as_row() for s in samples]
    out.mkdir(parents=True, exist_ok=True)
    stem = path.stem
    with (out/f'{stem}.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    last = samples[-1]
    summary = dict(scenario=scenario.name, samples=len(samples), final_time_s=last.time_s,
                   collision=last.collision, final_ego_speed_kmh=last.ego.speed_kmh,
                   final_target_speed_kmh=last.target.speed_kmh, final_gap_m=last.gap_m,
                   min_sampled_gap_m=min(s.gap_m for s in samples), ego_travel_m=last.ego.position_m,
                   collision_time_s=last.time_s if last.collision else None)
    (out/f'{stem}.json').write_text(json.dumps(summary, indent=2, allow_nan=False)+'\n',encoding='utf-8')
    fig, ax = plt.subplots(3,1,figsize=(9,8),sharex=True,layout='constrained')
    times = [r['time_s'] for r in rows]
    ax[0].plot(times,[r['ego_speed_kmh'] for r in rows],label='Ego'); ax[0].plot(times,[r['target_speed_kmh'] for r in rows],label='Target'); ax[0].set_ylabel('Speed (km/h)'); ax[0].legend()
    ax[1].plot(times,[r['true_gap_m'] for r in rows]); ax[1].set_ylabel('True gap (m)'); ax[1].axhline(0,linestyle='--',color='gray')
    # Commands in a sample refer to the interval ending at that sample.
    ax[2].step(times,[r['brake_pct'] for r in rows],where='pre'); ax[2].set_ylabel('Brake (%)'); ax[2].set_xlabel('Simulated time (s)'); ax[2].set_ylim(-5,105)
    for a in ax:
        a.grid(alpha=.25)
        if last.collision: a.axvline(last.time_s,color='red',linestyle=':')
    fig.suptitle(scenario.name+' | J03 scripted commands')
    fig.savefig(out/f'{stem}.png',dpi=140); plt.close(fig)
    print(f'[RESULT] {stem}: collision={last.collision} | t={last.time_s:.4f} s | ego={last.ego.speed_kmh:.4f} km/h | gap={last.gap_m:.4f} m | travel={last.ego.position_m:.4f} m',flush=True)
    return summary


def main():
    p=argparse.ArgumentParser(); p.add_argument('--scenario',type=Path); p.add_argument('--output',type=Path,default=ROOT/'reports'/'test_results'/'J03'); args=p.parse_args()
    paths=[args.scenario] if args.scenario else sorted((ROOT/'scenarios'/'j03').glob('*.json'))
    if not paths: raise SystemExit('No scenarios found')
    print('[J03] Vehicle dynamics simulation | dt=0.1 s',flush=True)
    for path in paths:
        print(f'[RUN] {path.name}',flush=True); export(path,args.output)
    print(f'[PASS] {len(paths)} scenarios executed. Outputs: {args.output.resolve()}',flush=True)

if __name__=='__main__': main()
