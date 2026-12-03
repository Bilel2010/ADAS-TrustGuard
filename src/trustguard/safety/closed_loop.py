"""J10 comparative closed-loop simulation; never accesses a physical CAN interface."""
from collections import Counter
import math
from trustguard.simulation.dynamics import VehicleSimulator, DT
from trustguard.sensors.perception import RadarSensor, CameraSensor
from trustguard.communication.ecus import AEBECU, BrakeECU
from trustguard.communication.network import VirtualNetwork
from trustguard.communication.protocol import NAMES, SENSOR_NAMES, observation_signals, speed_signals, brake_signals
from trustguard.fault_injection.injector import Injector
from trustguard.adas.scenarios import summarize
from .supervisor import Supervisor

MODES=('A','B','C')
def guarded_brake(frames,expected,tick,ecu):
    """Local simulator command gate, not cryptographic CAN authentication."""
    messages=[v for n,v in frames if n==NAMES[3]]
    if len(messages)!=1 or any(messages[0].get(k)!=v for k,v in expected.items()):
        return 0., ['BrakeRequest:LOCAL_AUTHORIZATION_MISMATCH']
    return ecu.cycle(frames,tick)

def run_supervised(scenario,mode='B',detector=None,network_factory=VirtualNetwork):
    if mode not in MODES or (mode=='C' and detector is None): raise ValueError('invalid mode or missing detector')
    sc=scenario.base; d=sc.dynamics
    sim=VehicleSimulator(d.ego_speed_kmh,d.target_speed_kmh,d.initial_gap_m)
    sensors=(RadarSensor(sc.radar,sc.seed*2),CameraSensor(sc.camera,sc.seed*2+1))
    injector=Injector(scenario.events); aeb=AEBECU(sc); brake_ecu=BrakeECU()
    sup=Supervisor(sc.controller,sc.fusion,detector=detector if mode=='C' else None) if mode!='A' else None
    rows=[]; log=[]; idx=0
    with network_factory() as net:
        for tick in range(d.duration_ticks+1):
            s=sim.sample
            if s.collision or tick==d.duration_ticks:
                rows.append(dict(**s.as_row(),aeb_state='TERMINAL',applied_brake_pct=None,interval_s=0.)); break
            if idx+1<len(d.commands) and d.commands[idx+1].start_tick==tick: idx+=1
            generated=[]
            for sensor in sensors:
                obs=sensor.observe(s,injector.visibility(tick,sc.visibility)); generated.append((SENSOR_NAMES[obs.sensor],observation_signals(obs,tick)))
            records,_=injector.transform(tick,generated)
            for name,data in records: net.send(name,data)
            net.send(NAMES[2],speed_signals(s.ego.speed_mps,tick))
            received=net.receive('aeb'); r,c,f,baseline,events=aeb.cycle(received,tick)
            speed=aeb.monitor.current(NAMES[2],tick); counts=Counter(n for n,_ in received)
            ages={n:aeb.monitor.age_status(n,tick) for n in NAMES[:3]}
            result=sup.update(tick,r,c,speed['Speed_mps'] if speed else None,counts,ages,events) if sup else None
            decision=result.authorized if result else baseline
            expected=brake_signals(decision,tick); net.send(NAMES[3],expected)
            frames=net.receive('brake')
            brake,brake_events=guarded_brake(frames,expected,tick,brake_ecu) if sup else brake_ecu.cycle(frames,tick)
            net.drain(); nxt=sim.step(brake_pct=brake,target_accel_mps2=d.commands[idx].target_accel_mps2)
            rows.append(dict(**s.as_row(),aeb_state=decision.state,applied_brake_pct=brake,interval_s=nxt.time_s-s.time_s))
            # Labels and plant truth are logged AFTER decision, never passed into Supervisor.
            log.append(dict(tick=tick,time_s=tick*DT,mode=mode,supervisor_state=result.state if result else 'BASELINE',
                reasons=';'.join(result.reasons) if result else baseline.reason,source=result.source if result else 'fused' if f.status=='NORMAL' else 'none',
                ai_score=result.ai_score if result else None,ai_alert=result.ai_alert if result else False,
                recovery_streak=result.recovery_streak if result else 0,disagreement_streak=result.disagreement_streak if result else 0,
                radar_streak=result.radar_streak if result else 0,camera_streak=result.camera_streak if result else 0,
                radar_distance_m=r.distance_m,camera_distance_m=c.distance_m,fusion_status=f.status,
                ego_speed_mps=speed['Speed_mps'] if speed else None,baseline_brake_pct=baseline.brake_pct,
                authorized_brake_pct=decision.brake_pct,applied_brake_pct=brake,aeb_state=decision.state,
                decision_reason=decision.reason,network_events=';'.join(events+brake_events),
                exposure=int(bool(injector.active(tick)))))
        trace=list(net.trace); invalid=list(net.invalid)
    return rows,log,trace,invalid

def metrics(result):
    rows,log,trace,invalid=result
    return dict(**summarize(rows),cycles=len(log),frames=len(trace),invalid_frames=len(invalid),
                supervisor_states=dict(Counter(r['supervisor_state'] for r in log)),
                source_cycles=dict(Counter(r['source'] for r in log)),ai_alert_cycles=sum(r['ai_alert'] for r in log),
                network_event_cycles=sum(bool(r['network_events']) for r in log),
                ai_unavailable_cycles=sum('AI_UNAVAILABLE' in r['reasons'] for r in log))
