"""Run paired independent trajectories using J06 ECU consumers unchanged."""
from dataclasses import dataclass
from pathlib import Path
from collections import Counter
import json, math
from trustguard.adas.scenarios import AEBScenario, summarize
from trustguard.simulation.dynamics import VehicleSimulator, DT
from trustguard.sensors.perception import RadarSensor, CameraSensor
from trustguard.communication.ecus import AEBECU, BrakeECU
from trustguard.communication.network import VirtualNetwork
from trustguard.communication.protocol import NAMES, SENSOR_NAMES, observation_signals, speed_signals, brake_signals
from .injector import Event, Injector, FAMILIES

ROOT=Path(__file__).resolve().parents[3]
@dataclass(frozen=True)
class FaultScenario:
    name: str
    base: AEBScenario
    events: tuple
    @classmethod
    def load(cls,path):
        raw=json.loads(Path(path).read_text(encoding='utf-8-sig'))
        return cls.from_dict(raw)
    @classmethod
    def from_dict(cls,raw):
        name=raw['name']; base=raw['base']
        if not isinstance(name,str) or not name or not name.replace('_','').isalnum(): raise ValueError('invalid scenario name')
        if not isinstance(base,str) or not base.endswith('.json') or Path(base).name!=base or '/' in base or '\\' in base: raise ValueError('invalid base scenario')
        sc=AEBScenario.load(ROOT/'scenarios/j05'/base)
        events=tuple(Event(**e) for e in raw['events']); Injector(events)
        if any(e.end_tick>sc.dynamics.duration_ticks for e in events): raise ValueError('event exceeds scenario duration')
        return cls(name,sc,events)

def run_fault_loop(scenario,enabled=True,network_factory=VirtualNetwork):
    sc=scenario.base; d=sc.dynamics
    sim=VehicleSimulator(d.ego_speed_kmh,d.target_speed_kmh,d.initial_gap_m)
    sensors=(RadarSensor(sc.radar,sc.seed*2),CameraSensor(sc.camera,sc.seed*2+1))
    injector=Injector(scenario.events if enabled else ()); aeb=AEBECU(sc); brake_ecu=BrakeECU()
    rows=[]; observed=[]; labels=[]; idx=0
    with network_factory() as net:
        for tick in range(d.duration_ticks+1):
            s=sim.sample
            if s.collision or tick==d.duration_ticks:
                rows.append(dict(**s.as_row(),aeb_state='TERMINAL',applied_brake_pct=None,interval_s=0.))
                break
            if idx+1<len(d.commands) and d.commands[idx+1].start_tick==tick: idx+=1
            v=injector.visibility(tick,sc.visibility)
            generated=[]
            for sensor in sensors:
                obs=sensor.observe(s,v); generated.append((SENSOR_NAMES[obs.sensor],observation_signals(obs,tick)))
            records,effects=injector.transform(tick,generated)
            for name,data in records: net.send(name,data)
            net.send(NAMES[2],speed_signals(s.ego.speed_mps,tick))
            received=net.receive('aeb')
            r,c,f,decision,events=aeb.cycle(received,tick)
            speed=aeb.monitor.current(NAMES[2],tick)
            net.send(NAMES[3],brake_signals(decision,tick))
            brake,brake_events=brake_ecu.cycle(net.receive('brake'),tick); net.drain()
            nxt=sim.step(brake_pct=brake,target_accel_mps2=d.commands[idx].target_accel_mps2)
            counts=Counter(name for name,_ in received); active=injector.active(tick)
            ttc=decision.ttc_s
            obsrow=dict(tick=tick,time_s=tick*DT,radar_distance_m=r.distance_m,camera_distance_m=c.distance_m,
                radar_quality=r.quality,camera_quality=c.quality,radar_status=r.status,camera_status=c.status,
                ego_speed_mps=speed['Speed_mps'] if speed else None,fusion_status=f.status,fused_distance_m=f.distance_m,
                residual_m=abs(r.distance_m-c.distance_m) if r.available and c.available else None,
                estimated_closing_mps=decision.closing_speed_mps,ttc_s=ttc if ttc is not None and math.isfinite(ttc) else None,
                ttc_infinite=ttc==math.inf,radar_message_count=counts[NAMES[0]],camera_message_count=counts[NAMES[1]],
                radar_age_status=aeb.monitor.age_status(NAMES[0],tick),camera_age_status=aeb.monitor.age_status(NAMES[1],tick),
                network_events=';'.join(events+brake_events),network_event_count=len(events+brake_events),
                aeb_state=decision.state,proposed_brake_pct=decision.brake_pct,applied_brake_pct=brake)
            observed.append(obsrow)
            # Independent labels: exposure to configured perturbations, not oracle detection of harmful behavior.
            families={FAMILIES[e.kind] for e in active}; kinds={e.kind for e in active}
            if 'delayed_delivery' in effects: families.add('SAFETY'); kinds.add('delay')
            labels.append(dict(tick=tick,anomaly=int(bool(families)),families=';'.join(sorted(families)),kinds=';'.join(sorted(kinds)),effects=';'.join(effects)))
            rows.append(dict(**s.as_row(),aeb_state=decision.state,applied_brake_pct=brake,interval_s=nxt.time_s-s.time_s))
        trace=list(net.trace); invalid=list(net.invalid)
    return rows,observed,labels,trace,invalid

def metrics(result):
    rows,observed,labels,trace,invalid=result
    return dict(**summarize(rows),frames=len(trace),invalid_frames=len(invalid),
        labeled_cycles=sum(r['anomaly'] for r in labels),cycles=len(labels),network_event_cycles=sum(bool(r['network_events']) for r in observed),
        fusion_states=dict(Counter(r['fusion_status'] for r in observed)))
