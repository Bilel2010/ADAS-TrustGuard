import argparse,json
from pathlib import Path
from verify_j08 import verify
from trustguard.ai.training import train
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--dataset-run',default='j08');p.add_argument('--run-name',default='j09');p.add_argument('--allow-test-double',action='store_true');a=p.parse_args()
    print('[J09] Verifying J08 dataset before fitting',flush=True)
    summary=verify(ROOT,a.dataset_run)
    config=json.loads((ROOT/'configs/ai/j09.json').read_text(encoding='utf-8'))
    train(ROOT,a.dataset_run,a.run_name,config,summary,allow_test_double=a.allow_test_double,progress=lambda s:print(s,flush=True))
