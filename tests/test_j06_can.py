from pathlib import Path
from collections import defaultdict
import pytest
from trustguard.communication.protocol import (NAMES, DBCCodec, header, observation_signals, speed_signals, brake_signals, to_observation, validate)
from trustguard.communication.monitor import FreshnessMonitor
from trustguard.communication.network import VirtualNetwork
from trustguard.communication.ecus import AEBECU, BrakeECU, run_can_loop
from trustguard.adas.controller import Decision
from trustguard.adas.scenarios import AEBScenario, run_closed_loop, summarize
from trustguard.sensors.perception import Observation

ROOT=Path(__file__).resolve().parents[1]
FILES=sorted((ROOT/'scenarios/j05').glob('*.json'))

def values(tick=0, counter=None):
    v=speed_signals(10.,tick)
    if counter is not None: v['Counter']=counter
    return v

@pytest.mark.parametrize('tick',[0,1,255,256,257])
def test_header(tick): assert header(tick)=={'Tick':tick,'Counter':tick%256}

def test_observation_roundtrip():
    obs=Observation('camera',.2,30.123,.8,'OK')
    assert to_observation(NAMES[1],observation_signals(obs,2))==obs

@pytest.mark.parametrize('status',['DROPOUT','OUT_OF_RANGE'])
def test_missing_not_zero(status):
    obs=Observation('radar',0,None,0.,status); v=observation_signals(obs,0)
    assert v['Distance_m']==0 and to_observation(NAMES[0],v).distance_m is None

def test_missing_invalid_payload():
    with pytest.raises(ValueError): validate(NAMES[0],dict(header(0),Distance_m=5.,Quality=0.,Status=2))

def test_bad_brake_state():
    with pytest.raises(ValueError): validate(NAMES[3],dict(header(0),Brake_pct=100,State=1))

def test_bad_timestamp():
    with pytest.raises(ValueError): observation_signals(Observation('radar',0,5.,1.,'OK'),1)

@pytest.mark.parametrize('tick,now,expected',[(0,0,'FRESH'),(0,3,'FRESH'),(0,4,'STALE')])
def test_tc02_age(tick,now,expected):
    m=FreshnessMonitor(); assert m.ingest(NAMES[2],values(tick),tick).accepted
    assert m.age_status(NAMES[2],now)==expected

def test_missing(): assert FreshnessMonitor().age_status(NAMES[0],0)=='MISSING'

def test_current_only():
    m=FreshnessMonitor(); m.ingest(NAMES[2],values(),0)
    assert m.current(NAMES[2],1) is None and m.age_status(NAMES[2],1)=='FRESH'

@pytest.mark.parametrize('tick,now,counter,reason',[(0,1,0,'DUPLICATE_OR_OLD'),(1,1,0,'REPEATED_COUNTER'),(1,1,4,'COUNTER_MISMATCH'),(2,1,2,'FUTURE'),(1,5,1,'STALE')])
def test_tc09_anomaly(tick,now,counter,reason):
    m=FreshnessMonitor(); m.ingest(NAMES[2],values(),0)
    check=m.ingest(NAMES[2],values(tick,counter),now)
    assert not check.accepted and check.reason==reason and m.latest[NAMES[2]]['Tick']==0

def test_rollover():
    m=FreshnessMonitor(); assert m.ingest(NAMES[2],values(255),255).accepted
    assert m.ingest(NAMES[2],values(256),256).reason=='OK'

def test_gap():
    m=FreshnessMonitor(); m.ingest(NAMES[2],values(),0)
    check=m.ingest(NAMES[2],values(2),2); assert check.accepted and check.reason=='GAP'

def test_brake_missing(): assert BrakeECU().cycle([],0)[0]==0

def test_brake_rejects_stale():
    b=BrakeECU(); req=brake_signals(Decision(0,'BRAKING',100,'test'),0)
    assert b.cycle([(NAMES[3],req)],0)[0]==100
    assert b.cycle([(NAMES[3],req)],4)[0]==0

def test_speed_missing():
    aeb=AEBECU(AEBScenario.load(FILES[0])); *_,decision,events=aeb.cycle([],0)
    assert decision.state=='UNAVAILABLE' and decision.brake_pct==0 and 'EgoSpeed:MISSING' in events

# Test double for software routing only, does not validate CAN/DBC.
class MemoryNetwork:
    def __init__(self): self.q=defaultdict(list); self.trace=[]; self.invalid=[]
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def send(self,name,values):
        self.trace.append(dict(message=name,**values))
        for node in ('aeb','brake'): self.q[node].append((name,dict(values)))
    def receive(self,node): return self.q.pop(node,[])
    def drain(self): self.q.clear()

@pytest.mark.parametrize('path',FILES,ids=lambda p:p.stem)
def test_routing_double(path):
    s=AEBScenario.load(path); rows,trace,invalid=run_can_loop(s,MemoryNetwork)
    direct=summarize(run_closed_loop(s)); actual=summarize(rows)
    assert direct['collision']==actual['collision']
    assert actual['min_gap_m']==pytest.approx(direct['min_gap_m'],abs=1e-7)
    assert len(trace)==4*sum(r['interval_s']>0 for r in rows) and not invalid
    assert not any(r['network_events'] for r in rows)

# Actual dependencies REQUIRED on target; absence is a failure, not a hidden skip.
@pytest.mark.parametrize('name,signals',[(NAMES[0],dict(header(256),Distance_m=12.345,Quality=.83,Status=0)),(NAMES[1],dict(header(0),Distance_m=0,Quality=0,Status=2)),(NAMES[2],speed_signals(12.345,1)),(NAMES[3],brake_signals(Decision(.1,'BRAKING',100.,'test'),1))])
def test_can_dbc_roundtrip(name,signals):
    codec=DBCCodec(); frame=codec.encode(name,signals); decoded,data=codec.decode(frame)
    assert len(frame.data)==8 and not frame.is_extended_id and decoded==name
    assert data==pytest.approx(signals,abs=.00001)

def test_can_wrong_dlc():
    import can
    codec=DBCCodec()
    with pytest.raises(ValueError): codec.decode(can.Message(arbitration_id=256,is_extended_id=False,data=b'\x00'))

def test_can_unknown_id():
    import can
    codec=DBCCodec()
    with pytest.raises(ValueError): codec.decode(can.Message(arbitration_id=100,is_extended_id=False,data=bytes(8)))

def test_can_virtual_bus():
    with VirtualNetwork() as net:
        net.send(NAMES[2],values())
        received=net.receive('aeb'); assert received[0][0]==NAMES[2] and received[0][1]['Speed_mps']==10
        net.drain(); assert len(net.trace)==1 and net.trace[0]['can_id']=='0x102'

def test_can_isolation():
    with VirtualNetwork() as a, VirtualNetwork() as b:
        a.send(NAMES[2],values()); assert not b.receive('aeb')

@pytest.mark.parametrize('path',FILES,ids=lambda p:p.stem)
def test_can_scenario(path):
    s=AEBScenario.load(path); rows,trace,invalid=run_can_loop(s)
    direct=summarize(run_closed_loop(s)); actual=summarize(rows)
    assert direct['collision']==actual['collision']
    assert len(trace)==4*sum(r['interval_s']>0 for r in rows) and not invalid
    assert not any(r['network_events'] for r in rows)
    assert all(r['applied_brake_pct']==r['proposed_brake_pct'] for r in rows)

class QuantizedMemoryNetwork(MemoryNetwork):
    """Approximate DBC precision only; does not exercise cantools or python-can."""
    def send(self,name,values):
        values=dict(values)
        for key,precision in [('Distance_m',3),('Quality',2),('Speed_mps',3),('Brake_pct',2)]:
            if key in values: values[key]=round(values[key],precision)
        super().send(name,values)

@pytest.mark.parametrize('path',FILES,ids=lambda p:p.stem)
def test_quantized_routing_double(path):
    s=AEBScenario.load(path); rows,trace,invalid=run_can_loop(s,QuantizedMemoryNetwork)
    direct=summarize(run_closed_loop(s)); actual=summarize(rows)
    assert direct['collision']==actual['collision']
    assert len(trace)==4*sum(r['interval_s']>0 for r in rows) and not invalid
    assert not any(r['network_events'] for r in rows)
