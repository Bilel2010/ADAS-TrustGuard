"""J10 academic safety supervision. Only deterministic evidence authorizes braking."""
from dataclasses import dataclass, replace
import math
from trustguard.adas.controller import AEBController, AEBConfig, Decision
from trustguard.sensors.fusion import FusionResult, FusionConfig, fuse
from trustguard.sensors.perception import Observation
from trustguard.simulation.dynamics import DT, MAX_SPEED
from trustguard.dataset.features import FeatureExtractor
from trustguard.communication.protocol import NAMES

@dataclass(frozen=True)
class SupervisorConfig:
    recovery_cycles: int = 5
    single_source_cycles: int = 3
    disagreement_cycles: int = 2
    ai_cycles: int = 2
    jump_margin_m: float = 1.5
    def __post_init__(self):
        for n,lo in [('recovery_cycles',5),('single_source_cycles',3),('disagreement_cycles',1),('ai_cycles',1)]:
            v=getattr(self,n)
            if type(v) is not int or not lo<=v<=100: raise ValueError(n)
        if self.disagreement_cycles>2: raise ValueError('disagreement deadline')
        if not math.isfinite(self.jump_margin_m) or not 0<=self.jump_margin_m<=5: raise ValueError('jump margin')

@dataclass(frozen=True)
class Supervision:
    tick: int
    state: str
    reasons: tuple
    source: str
    authorized: Decision
    ai_score: float | None
    ai_alert: bool
    disagreement_streak: int
    recovery_streak: int
    radar_streak: int
    camera_streak: int

class Supervisor:
    """Inputs are decoded observations, pre-decision network facts and ideal ego odometry.
    No labels, scenario metadata, ground truth or externally supplied brake requests.
    AI affects advisory state only; a separate deterministic controller owns the command.
    """
    def __init__(self,aeb_config=AEBConfig(),fusion_config=FusionConfig(),config=SupervisorConfig(),detector=None):
        self.cfg=config; self.fusion=fusion_config; self.detector=detector
        self.controllers={k:AEBController(aeb_config) for k in ('fused','radar','camera')}
        self.features=FeatureExtractor(); self.prev={}; self.streak={'radar':0,'camera':0}
        self.last_tick=None; self.disagreement=0; self.recovery=0; self.ai_streak=0; self.state='NORMAL'
    def update(self,tick,radar,camera,speed,counts,ages,events=()):
        if type(tick) is not int or tick<0 or (self.last_tick is not None and tick!=self.last_tick+1): raise ValueError('nonconsecutive supervisor ticks')
        t=tick*DT
        if radar.sensor!='radar' or camera.sensor!='camera' or any(not math.isclose(o.time_s,t,abs_tol=1e-8,rel_tol=0) for o in (radar,camera)): raise ValueError('sensor timestamp/order')
        # FeatureExtractor sees the original received perception, not fallback or AI output.
        f=fuse(radar,camera,self.fusion)
        speed_ok=speed is not None and not isinstance(speed,bool) and math.isfinite(speed) and 0<=speed<=16.667 and counts.get(NAMES[2],0)==1 and ages.get(NAMES[2])=='FRESH' and not any(e.startswith(NAMES[2]+':') for e in events)
        row=dict(tick=tick,radar_distance_m=radar.distance_m,camera_distance_m=camera.distance_m,radar_quality=radar.quality,camera_quality=camera.quality,radar_status=radar.status,camera_status=camera.status,ego_speed_mps=speed if speed_ok else None,fused_distance_m=f.distance_m,fusion_status=f.status,radar_message_count=counts.get(NAMES[0],0),camera_message_count=counts.get(NAMES[1],0),radar_age_status=ages.get(NAMES[0],'MISSING'),camera_age_status=ages.get(NAMES[1],'MISSING'))
        features=self.features.update(row)
        reasons=[]; eligible={}; raw={}
        for o,name,limit in ((radar,NAMES[0],120.),(camera,NAMES[1],100.)):
            k=o.sensor; d=o.distance_m
            raw[k]=o.available and o.quality>=max(.5,self.fusion.min_quality)
            ok=raw[k] and d<=limit and counts.get(name,0)==1 and ages.get(name)=='FRESH' and not any(e.startswith(name+':') for e in events)
            if ok and k in self.prev and abs(d-self.prev[k])>MAX_SPEED*DT+self.cfg.jump_margin_m: ok=False; reasons.append(k+':JUMP')
            if ok: self.streak[k]+=1; self.prev[k]=d
            else: self.streak[k]=0; self.prev.pop(k,None); reasons.append(k+':NOT_ELIGIBLE')
            eligible[k]=ok
        conflict=all(raw.values()) and f.disagreement_m is not None and f.disagreement_m>min(5.,self.fusion.max_disagreement_m)
        self.disagreement=self.disagreement+1 if conflict else 0
        if conflict: reasons.append('DISAGREEMENT_PERSISTENT' if self.disagreement>=self.cfg.disagreement_cycles else 'DISAGREEMENT')
        if conflict:
            self.streak={"radar":0,"camera":0}; self.prev.clear()
        if not speed_ok: reasons.append('EGO_SPEED_INVALID')
        # Controllers maintain independent causal histories. Never blend disagreeing sources.
        choices={}
        for k in ('fused','radar','camera'):
            ok=speed_ok and (all(eligible.values()) and not conflict and f.status=='NORMAL' if k=='fused' else eligible[k] and not conflict)
            distance=f.distance_m if k=='fused' else (radar.distance_m if k=='radar' else camera.distance_m)
            if speed_ok:
                obs=FusionResult(t,distance if ok else None,None,'NORMAL' if ok else 'UNAVAILABLE',())
                choices[k]=self.controllers[k].decide(obs,min(speed,MAX_SPEED))
            else:
                self.controllers[k].history.clear(); self.controllers[k].last_time=None
                choices[k]=Decision(t,'UNAVAILABLE',0.,'EGO_SPEED_INVALID')
        source='none'; decision=Decision(t,'UNAVAILABLE',0.,'NO_ADMISSIBLE_SOURCE')
        if not speed_ok or not any(eligible.values()): base='CRITICAL'
        elif conflict: base='CRITICAL' if self.disagreement>=self.cfg.disagreement_cycles else 'WARNING'
        elif all(eligible.values()) and f.status=='NORMAL':
            source='fused'; decision=choices[source]; base='NORMAL'
        elif sum(eligible.values())==1:
            k=next(k for k,v in eligible.items() if v)
            base='DEGRADED'
            if self.streak[k]>=self.cfg.single_source_cycles and choices[k].state!='INITIALIZING': source=k; decision=choices[k]
            else: reasons.append('SINGLE_SOURCE_WARMUP')
        else: base='CRITICAL'
        if source=='none': reasons.append('NO_AUTHORIZED_DISTANCE')
        else: reasons.append('SOURCE_'+source.upper())
        # Model failures cannot disable deterministic protection. Score cannot affect source or command.
        score=None; alert=False; ai_failed=False
        if self.detector is not None:
            try:
                score=float(self.detector.score([features])[0]); threshold=float(self.detector.threshold)
                if not math.isfinite(score) or not math.isfinite(threshold): raise ValueError('nonfinite AI')
                alert=score>=threshold
            except Exception:
                score=None; ai_failed=True; reasons.append('AI_UNAVAILABLE')
        self.ai_streak=self.ai_streak+1 if alert else 0
        if alert: reasons.append('AI_ADVISORY')
        if base=='NORMAL' and (self.ai_streak>=self.cfg.ai_cycles or ai_failed): base='WARNING'
        # Five coherent and fresh, hazard-free cycles before nominal recovery; no command latching.
        healthy=base=='NORMAL' and not events and not alert and decision.state=='NORMAL'
        if self.state!='NORMAL' and base=='NORMAL':
            self.recovery=self.recovery+1 if healthy else 0
            if self.recovery<self.cfg.recovery_cycles: base=self.state; reasons.append('RECOVERY_PENDING')
        else: self.recovery=0
        self.state=base; self.last_tick=tick
        if not math.isfinite(decision.brake_pct) or not 0<=decision.brake_pct<=100 or (decision.state=='BRAKING')!=(decision.brake_pct>0):
            decision=Decision(t,'UNAVAILABLE',0.,'INVALID_INTERNAL_COMMAND'); self.state='CRITICAL'; reasons.append('INVALID_INTERNAL_COMMAND')
        return Supervision(tick,self.state,tuple(reasons),source,decision,score,alert,self.disagreement,self.recovery,self.streak['radar'],self.streak['camera'])
