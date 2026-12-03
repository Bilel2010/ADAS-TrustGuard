"""Create summary plots from generated J08 metrics (not training data)."""
import argparse,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(); p.add_argument('--run-name',default='j08'); a=p.parse_args()
    import re
    if not re.fullmatch(r'j08(?:_[a-z0-9]+)*',a.run_name): raise ValueError('invalid run name')
    out=ROOT/'reports/test_results'/a.run_name.upper(); s=json.loads((out/'summary.json').read_text(encoding='utf-8')); splits=s['splits']; names=list(splits)
    fig,ax=plt.subplots(figsize=(8,4.5)); exposed=[splits[k]['exposed_rows'] for k in names]; post=[splits[k]['post_event_rows'] for k in names]; clean=[splits[k]['rows']-x-y for k,x,y in zip(names,exposed,post)]
    ax.bar(names,clean,label='Reference / pre-event'); ax.bar(names,exposed,bottom=clean,label='Exposed'); ax.bar(names,post,bottom=[x+y for x,y in zip(clean,exposed)],label='Post-event (excluded from binary evaluation)'); ax.set_ylabel('Observations'); ax.legend(); ax.set_title('J08 — Dataset composition'); fig.tight_layout(); fig.savefig(out/'split_distribution.png',dpi=150); plt.close(fig)
    kinds=sorted({kind for v in splits.values() for kind in v['exposure_by_kind']}); fig,ax=plt.subplots(figsize=(8,5)); left=[0]*len(kinds)
    for name in names:
        vals=[splits[name]['exposure_by_kind'].get(k,0) for k in kinds]; ax.barh(kinds,vals,left=left,label=name); left=[x+y for x,y in zip(left,vals)]
    ax.set_xlabel('Exposed observations'); ax.legend(); ax.set_title('J08 — Coverage by planned anomaly'); fig.tight_layout(); fig.savefig(out/'anomaly_distribution.png',dpi=150); plt.close(fig)
    print('[PASS] Summary figures generated:',out,flush=True)
if __name__=='__main__': main()
