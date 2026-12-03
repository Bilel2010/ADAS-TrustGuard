import argparse,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run-name',default='j09');a=p.parse_args(); folder=ROOT/'reports/test_results'/a.run_name.upper(); s=json.loads((folder/'summary.json').read_text(encoding='utf-8')); m=s['metrics']['test']
    fig,ax=plt.subplots(figsize=(8,4)); x=np.arange(3); names=['Rules','Isolation Forest','OR (exploratory)']; keys=['rules','isolation_forest','or_comparison']
    for i,k in enumerate(('precision','recall','f1','fpr')): ax.bar(x+(i-1.5)*.18,[m[v][k] or 0 for v in keys],.18,label=k)
    ax.set_xticks(x,names); ax.set_ylim(0,1.08); ax.legend(ncol=4,loc='upper center');ax.set_title('Test exposure classification');fig.tight_layout();fig.savefig(folder/'test_metrics.png',dpi=150);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(8,4));
    for ax,key in zip(axes,keys[:2]):
        d=m[key]; arr=np.array([[d['tn'],d['fp']],[d['fn'],d['tp']]]);ax.imshow(arr,cmap='Blues');ax.set_xticks([0,1],['Normal','Alert']);ax.set_yticks([0,1],['Normal','Exposed']);ax.set_title(key.replace('_',' '));ax.set_xlabel('Predicted');ax.set_ylabel('Reference')
        for i in range(2):
            for j in range(2): ax.text(j,i,str(arr[i,j]),ha='center',va='center',color='white' if arr[i,j]>arr.max()/2 else 'black')
    fig.tight_layout();fig.savefig(folder/'confusion_matrices.png',dpi=150);plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,4)); kinds=list(m['rules']['by_kind']); x=np.arange(len(kinds));
    for i,key in enumerate(keys[:2]):ax.bar(x+(i-.5)*.35,[m[key]['by_kind'][k]['recall'] or 0 for k in kinds],.35,label=names[i])
    ax.set_xticks(x,kinds,rotation=30,ha='right');ax.set_ylim(0,1.05);ax.set_ylabel('Recall');ax.legend();fig.tight_layout();fig.savefig(folder/'recall_by_kind.png',dpi=150);plt.close(fig)
    print('[PASS] Three J09 figures generated.',flush=True)
