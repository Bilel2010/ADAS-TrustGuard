"""Causal, explicit pre-decision feature contract shared with future J09/J10.
None is a missing value, never a fabricated physical distance.
"""
import math
from collections import deque
from trustguard.simulation.dynamics import DT

DISTANCES=('radar_distance_m','camera_distance_m','fused_distance_m')
NUMERIC=(*DISTANCES,'radar_quality','camera_quality','ego_speed_mps','radar_message_count','camera_message_count')
AGE_STATES=('FRESH','MISSING','STALE','FUTURE')
FUSION_STATES=('NORMAL','SINGLE_SOURCE','INCONSISTENT','UNAVAILABLE')
SENSOR_STATES=('OK','DROPOUT','OUT_OF_RANGE')
FEATURE_COLUMNS=(*NUMERIC,'residual_m',*(f'{k}_missing' for k in DISTANCES),'ego_speed_missing',
    *(f'{s}_status_{state.lower()}' for s in ('radar','camera') for state in SENSOR_STATES),
    *(f'{s}_age_{state.lower()}' for s in ('radar','camera') for state in AGE_STATES),
    *(f'fusion_{state.lower()}' for state in FUSION_STATES),
    *(f'{s}_closing_mps' for s in ('radar','camera','fused')),
    'residual_mean_5','residual_std_5','radar_missing_count_5','camera_missing_count_5','history_count_5')


def number(value,key):
    if value is None: return None
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
        raise ValueError(f'invalid numeric observation: {key}')
    return float(value)


class FeatureExtractor:
    """One instance per trajectory; strictly increasing consecutive ticks."""
    def __init__(self):
        self.history=deque(maxlen=5); self.last_tick=None
    def update(self,row):
        tick=row['tick']
        if type(tick) is not int or tick<0 or (self.last_tick is not None and tick!=self.last_tick+1):
            raise ValueError('nonconsecutive observation ticks')
        result={k:number(row[k],k) for k in NUMERIC}
        for k in DISTANCES:
            if result[k] is not None and not 0<=result[k]<=500: raise ValueError('distance outside contract')
            result[k+'_missing']=int(result[k] is None)
        for s in ('radar','camera'):
            q=result[s+'_quality']; count=result[s+'_message_count']; status=row[s+'_status']; age=row[s+'_age_status']
            if q is None or not 0<=q<=1 or count is None or count<0 or count!=int(count): raise ValueError('invalid quality or count')
            if status not in SENSOR_STATES or age not in AGE_STATES: raise ValueError('unknown sensor status')
            if (status=='OK')!=(result[s+'_distance_m'] is not None): raise ValueError('inconsistent sensor availability')
            if status!='OK' and q!=0: raise ValueError('missing sensor quality must be zero')
            for state in SENSOR_STATES: result[f'{s}_status_{state.lower()}']=int(status==state)
            for state in AGE_STATES: result[f'{s}_age_{state.lower()}']=int(age==state)
        speed=result['ego_speed_mps']
        if speed is not None and not 0<=speed<=16.667: raise ValueError('invalid ego speed')
        result['ego_speed_missing']=int(speed is None)
        f=row['fusion_status']
        if f not in FUSION_STATES or (f=='NORMAL')!=(result['fused_distance_m'] is not None): raise ValueError('invalid fusion status')
        for state in FUSION_STATES: result[f'fusion_{state.lower()}']=int(f==state)
        r,c=result['radar_distance_m'],result['camera_distance_m']
        result['residual_m']=abs(r-c) if r is not None and c is not None else None
        previous=self.history[-1] if self.history else None
        for s,k in zip(('radar','camera','fused'),DISTANCES):
            cur=result[k]; prev=previous[k] if previous else None
            result[s+'_closing_mps']=(prev-cur)/DT if prev is not None and cur is not None else None
        snapshot={k:result[k] for k in (*DISTANCES,'residual_m')}
        history=[*self.history,snapshot][-5:]
        residuals=[x['residual_m'] for x in history if x['residual_m'] is not None]
        mean=sum(residuals)/len(residuals) if residuals else None
        result['residual_mean_5']=mean
        result['residual_std_5']=math.sqrt(sum((x-mean)**2 for x in residuals)/len(residuals)) if residuals else None
        for s in ('radar','camera'): result[s+'_missing_count_5']=sum(x[s+'_distance_m'] is None for x in history)
        result['history_count_5']=len(history)
        self.history.append(snapshot); self.last_tick=tick
        return {k:result[k] for k in FEATURE_COLUMNS}
