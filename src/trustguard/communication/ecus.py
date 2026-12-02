"""ECU roles and closed-loop routing, simulation only."""
import math
from trustguard.simulation.dynamics import VehicleSimulator, DT, MAX_SPEED
from trustguard.sensors.perception import RadarSensor, CameraSensor, Observation
from trustguard.sensors.fusion import fuse, FusionResult
from trustguard.adas.controller import AEBController, Decision
from .protocol import NAMES, SENSOR_NAMES, observation_signals, speed_signals, brake_signals, to_observation, STATES
from .monitor import FreshnessMonitor
from .network import VirtualNetwork

class AEBECU:
    def __init__(self,scenario):
        self.monitor=FreshnessMonitor(); self.controller=AEBController(scenario.controller); self.fusion=scenario.fusion
    def cycle(self,frames,tick):
        events=[]
        for name,values in frames:
            if name not in NAMES[:3]: continue
            check=self.monitor.ingest(name,values,tick)
            if check.reason!='OK': events.append(f'{name}:{check.reason}')
        for name in NAMES[:3]:
            status=self.monitor.age_status(name,tick)
            if status!='FRESH': events.append(f'{name}:{status}')
        observations=[]
        for name,sensor in zip(NAMES[:2],('radar','camera')):
            values=self.monitor.current(name,tick)
            observations.append(to_observation(name,values) if values is not None else Observation(sensor,tick*DT,None,0.,'DROPOUT'))
        r,c=observations
        f=fuse(r,c,self.fusion)
        speed=self.monitor.current(NAMES[2],tick)
        if speed is None:
            # No fabricated speed sent to controller. Reset estimator after outage.
            self.controller.history.clear(); self.controller.last_time=None
            decision=Decision(tick*DT,'UNAVAILABLE',0.,'EGO_SPEED_UNAVAILABLE')
        else:
            decision=self.controller.decide(f,min(MAX_SPEED,speed['Speed_mps']))
        return r,c,f,decision,events

class BrakeECU:
    def __init__(self): self.monitor=FreshnessMonitor()
    def cycle(self,frames,tick):
        events=[]
        for name,values in frames:
            if name!=NAMES[3]: continue
            check=self.monitor.ingest(name,values,tick)
            if check.reason!='OK': events.append(f'{name}:{check.reason}')
        status=self.monitor.age_status(NAMES[3],tick)
        if status!='FRESH': events.append(f'{NAMES[3]}:{status}')
        values=self.monitor.current(NAMES[3],tick)
        # J06 nominal fallback only. Not a validated safety strategy.
        return (values['Brake_pct'] if values is not None else 0.),events


def run_can_loop(scenario,network_factory=VirtualNetwork):
    d=scenario.dynamics
    sim=VehicleSimulator(d.ego_speed_kmh,d.target_speed_kmh,d.initial_gap_m)
    radar=RadarSensor(scenario.radar,scenario.seed*2)
    camera=CameraSensor(scenario.camera,scenario.seed*2+1)
    aeb=AEBECU(scenario); brake_ecu=BrakeECU(); rows=[]; idx=0
    with network_factory() as net:
        for tick in range(d.duration_ticks+1):
            s=sim.sample
            if s.collision or tick==d.duration_ticks:
                rows.append(dict(**s.as_row(),fusion_status=None,fused_distance_m=None,aeb_state='TERMINAL',reason='CONTACT' if s.collision else 'END',proposed_brake_pct=None,applied_brake_pct=None,interval_s=0.,network_events='',ttc_s=None))
                break
            if idx+1<len(d.commands) and d.commands[idx+1].start_tick==tick: idx+=1
            # Only source ECUs have plant access. Consumer ECUs receive decoded values.
            for sensor in (radar,camera):
                obs=sensor.observe(s,scenario.visibility)
                net.send(SENSOR_NAMES[obs.sensor],observation_signals(obs,tick))
            net.send(NAMES[2],speed_signals(s.ego.speed_mps,tick))
            r,c,f,decision,events=aeb.cycle(net.receive('aeb'),tick)
            net.send(NAMES[3],brake_signals(decision,tick))
            brake,brake_events=brake_ecu.cycle(net.receive('brake'),tick)
            net.drain()
            nxt=sim.step(brake_pct=brake,target_accel_mps2=d.commands[idx].target_accel_mps2)
            ttc=decision.ttc_s
            rows.append(dict(**s.as_row(),fusion_status=f.status,fused_distance_m=f.distance_m,radar_distance_m=r.distance_m,camera_distance_m=c.distance_m,aeb_state=decision.state,reason=decision.reason,proposed_brake_pct=decision.brake_pct,applied_brake_pct=brake,interval_s=nxt.time_s-s.time_s,network_events=';'.join(events+brake_events),ttc_s=ttc if ttc is not None and math.isfinite(ttc) else None))
        trace=list(net.trace); invalid=list(net.invalid)
    return rows,trace,invalid
