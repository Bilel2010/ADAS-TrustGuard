"""J05 nominal AEB: simulation only, not a roadworthy controller."""
from collections import deque
from dataclasses import dataclass
import math
from trustguard.simulation.dynamics import DT, MAX_BRAKE, MAX_SPEED, bounded, finite
from trustguard.sensors.fusion import FusionResult


def time_to_collision(distance_m, closing_speed_mps):
    d=finite(distance_m,'distance_m'); c=finite(closing_speed_mps,'closing_speed_mps')
    if d<0: raise ValueError('negative distance')
    if d==0: return 0.0
    return d/c if c>0 else math.inf


def stopping_distance(speed_mps, decel_mps2=MAX_BRAKE, reaction_s=.3):
    v=bounded(speed_mps,0,MAX_SPEED,'speed_mps')
    a=bounded(decel_mps2,1e-6,MAX_BRAKE,'decel_mps2')
    t=bounded(reaction_s,0,5,'reaction_s')
    return v*t+v*v/(2*a)


@dataclass(frozen=True)
class AEBConfig:
    warning_ttc_s: float=3.0
    brake_ttc_s: float=1.5
    reaction_margin_s: float=.3
    distance_margin_m: float=3.0
    closing_deadband_mps: float=.5
    history_size: int=5

    def __post_init__(self):
        bounded(self.brake_ttc_s,.1,10,'brake_ttc_s')
        bounded(self.warning_ttc_s,self.brake_ttc_s,15,'warning_ttc_s')
        bounded(self.reaction_margin_s,0,5,'reaction_margin_s')
        bounded(self.distance_margin_m,0,20,'distance_margin_m')
        bounded(self.closing_deadband_mps,0,2,'closing_deadband_mps')
        if type(self.history_size) is not int or not 2<=self.history_size<=20:
            raise ValueError('history_size must be integer 2..20')


@dataclass(frozen=True)
class Decision:
    time_s: float
    state: str
    brake_pct: float
    reason: str
    closing_speed_mps: float | None=None
    ttc_s: float | None=None
    relative_brake_envelope_m: float | None=None
    ego_stopping_distance_m: float | None=None


class AEBController:
    """Consumes only J04 fusion and ideal ego odometry, never plant truth gap/target speed."""
    def __init__(self,config=AEBConfig()):
        self.config=config
        self.history=deque(maxlen=config.history_size)
        self.last_time=None

    def decide(self, observation: FusionResult, ego_speed_mps: float):
        if not isinstance(observation,FusionResult): raise TypeError('FusionResult required')
        v=bounded(ego_speed_mps,0,MAX_SPEED,'ego_speed_mps')
        t=finite(observation.time_s,'time_s')
        if t<0 or (self.last_time is not None and t<=self.last_time):
            raise ValueError('timestamps must be nonnegative and strictly increasing')
        if observation.status not in ('NORMAL','SINGLE_SOURCE','INCONSISTENT','UNAVAILABLE'):
            raise ValueError('unknown fusion state')
        d=observation.distance_m
        if observation.status=='NORMAL':
            d=finite(d,'distance_m')
            if d<0: raise ValueError('negative distance')
        elif d is not None: raise ValueError('unavailable fusion must not carry distance')
        if self.last_time is not None and not math.isclose(t-self.last_time,DT,abs_tol=1e-8,rel_tol=0):
            self.history.clear()
        self.last_time=t
        cfg=self.config
        stop=stopping_distance(v,reaction_s=cfg.reaction_margin_s)
        def result(state,brake,reason,c=None,ttc=None,envelope=None):
            return Decision(t,state,brake,reason,c,ttc,envelope,stop)
        if observation.status!='NORMAL':
            self.history.clear()
            return result('UNAVAILABLE',0.,'FUSION_'+observation.status)
        self.history.append((t,d))
        if d==0:
            return result('BRAKING' if v>0 else 'WARNING',100. if v>0 else 0.,'ZERO_MEASURED_GAP',ttc=0.)
        if len(self.history)<2:
            return result('INITIALIZING',0.,'NEED_TWO_OBSERVATIONS')
        # Least-squares slope of consecutive fused range observations.
        mt=sum(x for x,_ in self.history)/len(self.history)
        md=sum(y for _,y in self.history)/len(self.history)
        slope=sum((x-mt)*(y-md) for x,y in self.history)/sum((x-mt)**2 for x,_ in self.history)
        c=max(-MAX_SPEED,min(MAX_SPEED,-slope))
        if abs(c)<=cfg.closing_deadband_mps: c=0.
        ttc=time_to_collision(d,c)
        positive=max(c,0.)
        envelope=positive*cfg.reaction_margin_s+positive**2/(2*MAX_BRAKE)+cfg.distance_margin_m
        if v>0 and c>0 and (ttc<=cfg.brake_ttc_s or d<=envelope):
            return result('BRAKING',100.,'TTC_OR_BRAKING_ENVELOPE',c,ttc,envelope)
        if c>0 and (ttc<=cfg.warning_ttc_s or d<=1.5*envelope):
            return result('WARNING',0.,'APPROACHING_RISK',c,ttc,envelope)
        return result('NORMAL',0.,'NO_BRAKING_CRITERION',c,ttc,envelope)
