"""Deterministic simulation-time freshness and sequence monitoring."""
from dataclasses import dataclass
from .protocol import validate, integer, MAX_TICK, NAMES

@dataclass(frozen=True)
class Check:
    accepted: bool
    reason: str

class FreshnessMonitor:
    def __init__(self, max_age_ticks=3):
        self.max_age_ticks=integer(max_age_ticks,0,100,'max_age_ticks')
        self.latest={}
    def ingest(self,name,values,now):
        now=integer(now,0,MAX_TICK,'now')
        try: validate(name,values)
        except (ValueError,KeyError,TypeError): return Check(False,'INVALID')
        tick=int(values['Tick']); counter=int(values['Counter']); old=self.latest.get(name)
        if tick>now: return Check(False,'FUTURE')
        if now-tick>self.max_age_ticks: return Check(False,'STALE')
        if old is not None:
            if tick<=old['Tick']: return Check(False,'DUPLICATE_OR_OLD')
            if counter==old['Counter'] and (tick-old['Tick'])%256!=0: return Check(False,'REPEATED_COUNTER')
            if (counter-old['Counter'])%256!=(tick-old['Tick'])%256: return Check(False,'COUNTER_MISMATCH')
        self.latest[name]=dict(values)
        return Check(True,'GAP' if old is not None and tick-old['Tick']>1 else 'OK')
    def age_status(self,name,now):
        now=integer(now,0,MAX_TICK,'now')
        if name not in NAMES: raise ValueError('unknown message')
        old=self.latest.get(name)
        if old is None: return 'MISSING'
        age=now-old['Tick']
        if age<0: return 'FUTURE'
        return 'STALE' if age>self.max_age_ticks else 'FRESH'
    def current(self,name,now):
        # Current-cycle policy is more restrictive than monitor age threshold.
        old=self.latest.get(name)
        return dict(old) if old is not None and old['Tick']==now else None
