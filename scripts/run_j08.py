"""Generate the J08 dataset on the real isolated VirtualBus implementation."""
import argparse,json
from pathlib import Path
from trustguard.dataset.generation import make_plan
from trustguard.dataset.pipeline import build_dataset
ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--config',type=Path,default=ROOT/'configs/dataset/j08.json'); parser.add_argument('--run-name',default='j08'); args=parser.parse_args()
    config=json.loads(args.config.read_text(encoding='utf-8-sig')); plan=make_plan(**config)
    print(f'[J08] Dataset Engineering | groups={len(plan)} | trajectories={2*len(plan)} | VirtualBus only',flush=True)
    summary=build_dataset(plan,ROOT,args.run_name,progress=lambda s:print(s,flush=True))
    for name,stats in summary['splits'].items(): print(f'[SPLIT] {name}: groups={stats["groups"]} | trajectories={stats["trajectories"]} | rows={stats["rows"]} | exposed={stats["exposed_rows"]}',flush=True)
    print(f'[RESULT] observations={summary["observations"]} | features={summary["feature_count"]} | nominal fit rows={summary["nominal_fit_rows"]}',flush=True)
    print('[PASS] Dataset generated; outputs and checksums saved.',flush=True)
if __name__=='__main__': main()
