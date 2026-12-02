"""Run paired, independent closed-loop trajectories. Evaluation only sees truth."""
from dataclasses import dataclass
from pathlib import Path
import json
import math
from collections import Counter
from trustguard.simulation.dynamics import VehicleSimulator, DT, bounded
from trustguard.simulation.scenarios import Scenario
from trustguard.sensors.perception import SensorConfig, RadarSensor, CameraSensor
from trustguard.sensors.fusion import FusionConfig, fuse
from .controller import AEBConfig, AEBController


@dataclass(frozen=True)
class AEBScenario:
    dynamics: Scenario
    seed: int
    visibility: float
    radar: SensorConfig
    camera: SensorConfig
    fusion: FusionConfig
    controller: AEBConfig

    @classmethod
    def load(cls,path):
        return cls.from_dict(json.loads(Path(path).read_text(encoding='utf-8-sig')))

    @classmethod
    def from_dict(cls,data):
        d=Scenario.from_dict(data['dynamics'])
        if any(c.brake_pct or c.ego_accel_mps2 for c in d.commands):
            raise ValueError('J05 scenarios allow target commands only; ego controlled by AEB')
        seed=data['seed']
        if type(seed) is not int or seed<0: raise ValueError('invalid seed')
        return cls(d,seed,bounded(data['visibility'],0,1,'visibility'),SensorConfig(**data['radar']),
                   SensorConfig(**data['camera']),FusionConfig(**data.get('fusion',{})),AEBConfig(**data.get('controller',{})))


def run_closed_loop(scenario, enabled=True):
    d=scenario.dynamics
    sim=VehicleSimulator(d.ego_speed_kmh,d.target_speed_kmh,d.initial_gap_m)
    radar=RadarSensor(scenario.radar,scenario.seed*2)
    camera=CameraSensor(scenario.camera,scenario.seed*2+1)
    controller=AEBController(scenario.controller)
    rows=[]; idx=0
    for tick in range(d.duration_ticks+1):
        s=sim.sample
        if s.collision or tick==d.duration_ticks:
            rows.append(dict(**s.as_row(),fusion_status=None,fused_distance_m=None,radar_distance_m=None,camera_distance_m=None,
                             aeb_state='TERMINAL',reason='CONTACT' if s.collision else 'END',estimated_closing_mps=None,
                             ttc_s=None,ttc_infinite=False,relative_brake_envelope_m=None,ego_stopping_distance_m=None,
                             proposed_brake_pct=None,applied_brake_pct=None,interval_s=0.))
            break
        if idx+1<len(d.commands) and d.commands[idx+1].start_tick==tick: idx+=1
        r=radar.observe(s,scenario.visibility); c=camera.observe(s,scenario.visibility)
        f=fuse(r,c,scenario.fusion)
        decision=controller.decide(f,s.ego.speed_mps) # ideal ego speed, no true target/gap
        brake=decision.brake_pct if enabled else 0.
        nxt=sim.step(brake_pct=brake,target_accel_mps2=d.commands[idx].target_accel_mps2)
        ttc=decision.ttc_s
        rows.append(dict(**s.as_row(),fusion_status=f.status,fused_distance_m=f.distance_m,radar_distance_m=r.distance_m,camera_distance_m=c.distance_m,
                         aeb_state=decision.state,reason=decision.reason,estimated_closing_mps=decision.closing_speed_mps,
                         ttc_s=ttc if ttc is not None and math.isfinite(ttc) else None,ttc_infinite=ttc==math.inf,
                         relative_brake_envelope_m=decision.relative_brake_envelope_m,ego_stopping_distance_m=decision.ego_stopping_distance_m,
                         proposed_brake_pct=decision.brake_pct,applied_brake_pct=brake,interval_s=nxt.time_s-s.time_s))
    return rows


def summarize(rows):
    decisions=[r for r in rows if r['interval_s']>0]
    brakes=[r for r in decisions if r['applied_brake_pct']>0]
    last=rows[-1]
    return dict(collision=last['collision'],contact_time_s=last['time_s'] if last['collision'] else None,
                impact_ego_speed_kmh=last['ego_speed_kmh'] if last['collision'] else None,
                min_gap_m=min(r['true_gap_m'] for r in rows),final_gap_m=last['true_gap_m'],final_ego_speed_kmh=last['ego_speed_kmh'],
                first_brake_s=brakes[0]['time_s'] if brakes else None,brake_cycles=len(brakes),
                braking_duration_s=sum(r['interval_s'] for r in brakes),decision_states=dict(Counter(r['aeb_state'] for r in decisions)),
                unavailable_cycles=sum(r['aeb_state']=='UNAVAILABLE' for r in decisions),duration_s=last['time_s'])
