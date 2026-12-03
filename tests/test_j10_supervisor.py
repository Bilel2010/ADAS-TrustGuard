from pathlib import Path
import pytest
from trustguard.safety.supervisor import Supervisor,SupervisorConfig
from trustguard.safety.closed_loop import run_supervised,guarded_brake,metrics
from trustguard.sensors.perception import Observation
from trustguard.communication.protocol import NAMES,brake_signals
from trustguard.communication.ecus import BrakeECU
from trustguard.adas.controller import Decision
from trustguard.fault_injection.scenarios import FaultScenario,run_fault_loop
from test_j07_faults import MemoryNetwork
ROOT=Path(__file__).resolve().parents[1]
FILES=sorted((ROOT/'scenarios/j07').glob('*.json'))
class FixedDetector:
    threshold=.5
    def __init__(self,value): self.value=value
    def score(self,rows): return [self.value]
class FailedDetector:
    def score(self,rows): raise RuntimeError('model unavailable')

def step(s,t,r=40,c=40,rq=1.,cq=1.,speed=10.,counts=None,ages=None,events=()):
    obs=lambda k,d,q: Observation(k,t*.1,d,q if d is not None else 0.,'OK' if d is not None else 'DROPOUT')
    return s.update(t,obs('radar',r,rq),obs('camera',c,cq),speed,counts if counts is not None else dict.fromkeys(NAMES[:3],1),ages if ages is not None else dict.fromkeys(NAMES[:3],'FRESH'),events)

def test_nominal():
    s=Supervisor(); d=step(s,0); assert d.state=='NORMAL' and d.source=='fused' and d.authorized.brake_pct==0

def test_tc01_persistent_disagreement():
    s=Supervisor(); a=step(s,0,40,48); b=step(s,1,39,47)
    assert a.state=='WARNING' and a.disagreement_streak==1
    assert b.state=='CRITICAL' and 'DISAGREEMENT_PERSISTENT' in b.reasons
    assert all(x.source=='none' and x.authorized.brake_pct==0 for x in (a,b))

def test_tc03_boundary():
    assert step(Supervisor(),0,40,45).source=='fused'

def test_disagreement_resets():
    s=Supervisor(); step(s,0,40,48); assert step(s,1,40,40).disagreement_streak==0

def test_tc04_single_source():
    s=Supervisor(); results=[step(s,t,14-t, None) for t in range(3)]
    assert [x.source for x in results]==['none','none','radar']
    assert all(x.state=='DEGRADED' for x in results)
    assert results[-1].authorized.brake_pct==100

def test_camera_fallback():
    s=Supervisor(); results=[step(s,t,None,20-t) for t in range(3)]; assert results[-1].source=='camera'

def test_low_quality():
    s=Supervisor(); d=[step(s,t,30-t,30-t,cq=.2) for t in range(3)][-1]; assert d.source=='radar' and d.state=='DEGRADED'

def test_tc05_both_missing():
    d=step(Supervisor(),0,None,None); assert d.state=='CRITICAL' and d.source=='none' and d.authorized.brake_pct==0

@pytest.mark.parametrize('speed',[None,-1,float('nan'),17])
def test_invalid_speed(speed):
    d=step(Supervisor(),0,speed=speed); assert d.state=='CRITICAL' and d.authorized.brake_pct==0

def test_tc02_stale():
    s=Supervisor(); a=dict.fromkeys(NAMES[:3],'STALE'); assert step(s,0,ages=a).state=='CRITICAL'

def test_fresh_but_missing_current():
    d=step(Supervisor(),0,None,None); assert d.source=='none'

def test_excess_samples():
    counts=dict.fromkeys(NAMES[:3],1); counts[NAMES[1]]=3
    s=Supervisor(); d=[step(s,t,30-t,30-t,counts=counts) for t in range(3)][-1]; assert d.source=='radar'

def test_tc09_sequence_event():
    d=step(Supervisor(),0,events=('RadarObservation:REPEATED_COUNTER',)); assert d.state=='DEGRADED' and d.radar_streak==0

def test_jump_reject():
    s=Supervisor(); step(s,0); d=step(s,1,20,20); assert d.state=='CRITICAL' and 'radar:JUMP' in d.reasons

def test_range_reject():
    d=step(Supervisor(),0,130,130); assert d.state=='CRITICAL'

def test_no_single_source_without_history():
    s=Supervisor(); step(s,0,40,48); step(s,1,40,48); d=step(s,2,40,None); assert d.source=='none' and d.radar_streak==1

def test_tc07_recovery():
    s=Supervisor(); step(s,0,None,None)
    a=[step(s,t) for t in range(1,7)]
    # First coherent sample initializes the AEB; five subsequent hazard-free cycles required.
    assert [x.state for x in a]==['CRITICAL']*5+['NORMAL']
    assert a[-1].recovery_streak==5

def test_recovery_interrupted():
    s=Supervisor(); step(s,0,None,None); step(s,1); step(s,2); step(s,3,None,None); assert step(s,4).recovery_streak==0

def test_no_recovery_during_danger():
    s=Supervisor(); step(s,0,None,None)
    d=[step(s,t,20-t,20-t) for t in range(1,7)][-1]
    assert d.state!='NORMAL' and d.authorized.brake_pct==100

def test_ai_only_advisory():
    s=Supervisor(detector=FixedDetector(.9)); a=step(s,0); b=step(s,1)
    assert a.ai_alert and b.state=='WARNING' and b.authorized.brake_pct==0 and b.source=='fused'

def test_ai_does_not_veto_brake():
    b=Supervisor(); c=Supervisor(detector=FixedDetector(.9))
    for t in range(4): assert step(b,t,20-t,20-t).authorized==step(c,t,20-t,20-t).authorized

def test_ai_failure_preserves_brake():
    b=Supervisor(); c=Supervisor(detector=FailedDetector())
    for t in range(3):
        x=step(b,t,20-t,20-t); y=step(c,t,20-t,20-t); assert x.authorized==y.authorized and 'AI_UNAVAILABLE' in y.reasons

def test_invalid_ai_score():
    d=step(Supervisor(detector=FixedDetector(float('nan'))),0); assert d.ai_score is None and 'AI_UNAVAILABLE' in d.reasons

def test_watchdog_nonconsecutive():
    s=Supervisor(); step(s,0)
    with pytest.raises(ValueError): step(s,2)

@pytest.mark.parametrize('kw',[{'recovery_cycles':4},{'single_source_cycles':2},{'disagreement_cycles':3},{'jump_margin_m':-1},{'ai_cycles':0}])
def test_bad_config(kw):
    with pytest.raises(ValueError): SupervisorConfig(**kw)

def test_tc06_local_gate():
    expected=brake_signals(Decision(0,'BRAKING',100,'test'),0); b=BrakeECU()
    assert guarded_brake([(NAMES[3],expected)],expected,0,b)[0]==100

@pytest.mark.parametrize('kind',['missing','duplicate','modified','stale'])
def test_gate_rejects(kind):
    expected=brake_signals(Decision(.1,'BRAKING',100,'test'),1)
    frames={'missing':[],'duplicate':[(NAMES[3],expected)]*2,'modified':[(NAMES[3],dict(expected,Brake_pct=0))],'stale':[(NAMES[3],dict(expected,Tick=0))]}[kind]
    brake,events=guarded_brake(frames,expected,1,BrakeECU()); assert brake==0 and events

@pytest.mark.parametrize('path',FILES,ids=lambda p:p.stem)
def test_memory_comparison(path):
    sc=FaultScenario.load(path); a=run_supervised(sc,'A',network_factory=MemoryNetwork); b=run_supervised(sc,'B',network_factory=MemoryNetwork); c=run_supervised(sc,'C',FixedDetector(.9),MemoryNetwork)
    assert a[0]==run_fault_loop(sc,True,MemoryNetwork)[0]
    assert b[0]==c[0] and [r['authorized_brake_pct'] for r in b[1]]==[r['authorized_brake_pct'] for r in c[1]]
    assert all(0<=r['applied_brake_pct']<=100 and r['reasons'] for r in c[1])
    if path.stem in ('04_dropout','05_delay','07_duplicate','09_low_visibility'): assert metrics(a)['collision'] and not metrics(b)['collision']
    if path.stem=='11_no_closing_control': assert metrics(b)['brake_cycles']==0

@pytest.mark.parametrize('path',FILES,ids=lambda p:p.stem)
def test_virtual_can_j10(path):
    sc=FaultScenario.load(path); a=run_supervised(sc,'A'); b=run_supervised(sc,'B'); c=run_supervised(sc,'C',FixedDetector(.9))
    assert not a[3] and not b[3] and not c[3] and b[0]==c[0]
    assert metrics(b)['collision']==metrics(run_supervised(sc,'B',network_factory=MemoryNetwork))['collision']
