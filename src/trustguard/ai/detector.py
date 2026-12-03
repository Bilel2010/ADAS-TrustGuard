"""Nominal-only Isolation Forest. Scores are evidence, never brake commands."""
from pathlib import Path
import math
import numpy as np
import joblib
import sklearn
from sklearn.ensemble import IsolationForest
from trustguard.dataset.features import FEATURE_COLUMNS


def matrix(rows):
    """Strict allowlist/order; metadata is not accepted at inference."""
    out=[]
    for row in rows:
        if set(row)!=set(FEATURE_COLUMNS): raise ValueError('feature schema mismatch')
        values=[]
        for key in FEATURE_COLUMNS:
            value=row[key]
            if value is None or value=='': values.append(np.nan); continue
            if isinstance(value,bool): raise ValueError('boolean feature')
            v=float(value)
            if not math.isfinite(v): raise ValueError('nonfinite feature')
            values.append(v)
        out.append(values)
    if not out: raise ValueError('empty feature batch')
    return np.asarray(out,dtype=float)


def fit_medians(x):
    # If a feature is entirely missing in nominal Train, retain its column.
    # Zero is an internal numerical placeholder, not a physical measurement.
    return np.array([np.median(c[np.isfinite(c)]) if np.isfinite(c).any() else 0. for c in x.T])


def impute(x,medians):
    return np.where(np.isnan(x),medians,x)


class Detector:
    def __init__(self,model,medians,threshold=None):
        self.model=model; self.medians=np.asarray(medians); self.threshold=threshold
    @classmethod
    def fit(cls,rows,*,n_estimators=100,max_samples=256,seed=20261203):
        x=matrix(rows); medians=fit_medians(x)
        model=IsolationForest(n_estimators=n_estimators,max_samples=min(max_samples,len(x)),random_state=seed,n_jobs=1,contamination='auto')
        model.fit(impute(x,medians))
        return cls(model,medians)
    def score(self,rows):
        # sklearn score_samples: lower is more abnormal; negate for clarity.
        return -self.model.score_samples(impute(matrix(rows),self.medians))
    def predict(self,rows):
        if self.threshold is None: raise ValueError('threshold not calibrated')
        return self.score(rows)>=self.threshold
    def save(self,path):
        if self.threshold is None or not math.isfinite(self.threshold): raise ValueError('invalid threshold')
        joblib.dump(dict(schema=1,columns=list(FEATURE_COLUMNS),sklearn_version=sklearn.__version__,model=self.model,medians=self.medians,threshold=self.threshold),Path(path))
    @classmethod
    def load(cls,path):
        # Only load artifacts produced locally by this project; joblib is executable serialization.
        b=joblib.load(Path(path))
        if b['schema']!=1 or b['columns']!=list(FEATURE_COLUMNS) or b['sklearn_version']!=sklearn.__version__: raise ValueError('incompatible model artifact')
        if np.shape(b['medians'])!=(len(FEATURE_COLUMNS),) or not np.isfinite(b['medians']).all() or not math.isfinite(b['threshold']): raise ValueError('invalid artifact')
        return cls(b['model'],b['medians'],b['threshold'])


def rule_reasons(row):
    """Fixed, transparent comparator using only the J08 observable contract."""
    def n(k):
        v=row[k]; return None if v is None or v=='' else float(v)
    reasons=[]
    if n('residual_m') is not None and n('residual_m')>5: reasons.append('residual')
    if any(n(s+'_quality')<.5 for s in ('radar','camera')): reasons.append('quality')
    if any(n(s+'_age_fresh')!=1 for s in ('radar','camera')): reasons.append('freshness')
    if any(n(s+'_message_count')!=1 for s in ('radar','camera')): reasons.append('message_count')
    if any(n(s+'_distance_m_missing')==1 for s in ('radar','camera')) or n('ego_speed_missing')==1: reasons.append('missing')
    if n('fusion_inconsistent')==1: reasons.append('fusion_inconsistent')
    return reasons
