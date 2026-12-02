"""Bounded synthetic observation perturbations for the isolated TrustGuard lab.
No external interfaces, real vehicle IDs, or raw-frame construction.
"""
from dataclasses import dataclass
from collections import defaultdict
import math
from trustguard.communication.protocol import NAMES, validate

FAMILIES = dict(freeze='SAFETY', bias='SAFETY', dropout='SAFETY', delay='SAFETY',
                synthetic_value='SECURITY_SIM', duplicate='SECURITY_SIM',
                excess_samples='SECURITY_SIM', visibility='SOTIF')

@dataclass(frozen=True)
class Event:
    kind: str
    target: str
    start_tick: int
    end_tick: int
    value: float = 0.

    def __post_init__(self):
        if self.kind not in FAMILIES: raise ValueError('unknown event')
        if self.target not in (('environment',) if self.kind=='visibility' else NAMES[:2]):
            raise ValueError('only synthetic sensor observations are supported')
        if type(self.start_tick) is not int or type(self.end_tick) is not int or not 0<=self.start_tick<self.end_tick<=10000:
            raise ValueError('invalid event interval')
        if isinstance(self.value,bool) or not isinstance(self.value,(int,float)) or not math.isfinite(self.value):
            raise ValueError('invalid value')
        if self.kind in ('bias','synthetic_value') and not -30<=self.value<=30: raise ValueError('bounded distance offset required')
        if self.kind=='delay' and (self.value not in (1,2,3,4,5)): raise ValueError('delay must be 1..5 ticks')
        if self.kind=='excess_samples' and self.value not in (1,2,3): raise ValueError('extra observations must be 1..3')
        if self.kind=='visibility' and not 0<=self.value<=1: raise ValueError('invalid visibility')
        if self.kind in ('freeze','dropout','duplicate') and self.value!=0: raise ValueError('unused value must be zero')
        if self.kind=='duplicate' and self.start_tick==0: raise ValueError('previous sample required')

    def active(self,tick): return self.start_tick<=tick<self.end_tick

class Injector:
    def __init__(self,events=()):
        self.events=tuple(events); self.previous={}; self.frozen={}; self.pending=defaultdict(list)
        for i,a in enumerate(self.events):
            for b in self.events[i+1:]:
                if a.target==b.target and max(a.start_tick,b.start_tick)<min(a.end_tick,b.end_tick):
                    raise ValueError('overlapping events on same source are ambiguous')
    def active(self,tick): return tuple(e for e in self.events if e.active(tick))
    def visibility(self,tick,nominal):
        return next((e.value for e in self.active(tick) if e.kind=='visibility'),nominal)
    def transform(self,tick,observations):
        """Return synthetic message records to publish on the local virtual bus.
        Old records are unmodified copies; no payload construction outside J06 codec.
        """
        out=self.pending.pop(tick,[]); effects=[]
        if out: effects.append('delayed_delivery')
        active={e.target:e for e in self.active(tick)}
        for name,original in observations:
            values=dict(original); validate(name,values)
            e=active.get(name); prev=self.previous.get(name)
            self.previous[name]=dict(original)
            if e is None: out.append((name,values)); continue
            effects.append(e.kind+':'+name)
            if e.kind=='dropout': continue
            if e.kind=='delay':
                self.pending[tick+int(e.value)].append((name,values)); continue
            if e.kind=='freeze':
                held=self.frozen.setdefault(e,dict(prev if prev is not None else original))
                for key in ('Distance_m','Quality','Status'): values[key]=held[key]
            elif e.kind in ('bias','synthetic_value') and values['Status']==0:
                values['Distance_m']=min(500.,max(0.,values['Distance_m']+e.value))
            elif e.kind=='duplicate':
                if prev is not None: values=dict(prev)
            elif e.kind=='excess_samples':
                out.extend((name,dict(values)) for _ in range(int(e.value)))
            validate(name,values); out.append((name,values))
        return out,effects
