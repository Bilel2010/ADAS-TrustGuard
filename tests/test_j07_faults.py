from pathlib import Path
from collections import defaultdict
import pytest
from trustguard.fault_injection.injector import Event, Injector, FAMILIES
from trustguard.fault_injection.scenarios import FaultScenario, run_fault_loop, metrics
from trustguard.communication.protocol import NAMES, header
from trustguard.communication.ecus import run_can_loop
from trustguard.adas.scenarios import summarize
ROOT=Path(__file__).resolve().parents[1]
FILES=sorted((ROOT/'scenarios/j07').glob('*.json'))
R,C=NAMES[:2]
def record(tick,d=20.,name=R): return name,dict(header(tick),Distance_m=d,Quality=1.,Status=0)
def ev(kind,value=0,target=R,start=1,end=3): return Event(kind,target,start,end,value)
class MemoryNetwork:
    """Quantization test double, not a CAN or DBC test."""
    def __init__(self): self.q=defaultdict(list); self.trace=[]; self.invalid=[]
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def send(self,name,values):
        values=dict(values)
        for key,p in [('Distance_m',3),('Quality',2),('Speed_mps',3),('Brake_pct',2)]:
            if key in values: values[key]=round(values[key],p)
        self.trace.append(dict(message=name,**values))
        for node in ('aeb','brake'): self.q[node].append((name,dict(values)))
    def receive(self,node): return self.q.pop(node,[])
    def drain(self): self.q.clear()

def test_interval():
    e=ev('freeze'); assert [e.active(i) for i in range(4)]==[False,True,True,False]
@pytest.mark.parametrize('kw',[dict(kind='bad'),dict(target='BrakeRequest'),dict(start_tick=-1),dict(end_tick=1),dict(value=float('nan')),dict(value=1)])
def test_invalid_event(kw):
    data=dict(kind='freeze',target=R,start_tick=1,end_tick=3,value=0);data.update(kw)
    with pytest.raises(ValueError): Event(**data)
@pytest.mark.parametrize('kind,value',[('delay',0),('delay',6),('excess_samples',4),('bias',31),('synthetic_value',-31)])
def test_invalid_parameters(kind,value):
    with pytest.raises(ValueError): ev(kind,value)
def test_overlap():
    with pytest.raises(ValueError): Injector([ev('freeze'),ev('dropout')])
def test_freeze():
    i=Injector([ev('freeze')]); i.transform(0,[record(0,30)])
    o,_=i.transform(1,[record(1,25)]); assert o[0][1]['Distance_m']==30 and o[0][1]['Tick']==1
    o,_=i.transform(3,[record(3,10)]); assert o[0][1]['Distance_m']==10
@pytest.mark.parametrize('kind',['bias','synthetic_value'])
def test_offset(kind):
    i=Injector([ev(kind,8)]); src=record(1); out,_=i.transform(1,[src]); assert out[0][1]['Distance_m']==28 and src[1]['Distance_m']==20

def test_dropout():
    out,_=Injector([ev('dropout')]).transform(1,[record(1),record(1,name=C)]); assert [name for name,_ in out]==[C]
def test_delay_and_tail():
    i=Injector([ev('delay',2)]); assert not i.transform(1,[record(1)])[0]; i.transform(2,[record(2)])
    out,effects=i.transform(3,[record(3)]); assert [x[1]['Tick'] for x in out]==[1,3] and 'delayed_delivery' in effects

def test_duplicate():
    i=Injector([ev('duplicate')]); i.transform(0,[record(0,25)]); out,_=i.transform(1,[record(1,20)]); assert out==[record(0,25)]
def test_excess():
    out,_=Injector([ev('excess_samples',2)]).transform(1,[record(1)]); assert len(out)==3

def test_visibility():
    i=Injector([ev('visibility',.2,target='environment')]); assert i.visibility(0,1)==1 and i.visibility(1,1)==.2 and i.visibility(3,1)==1

@pytest.mark.parametrize('path',FILES,ids=lambda p:p.stem)
def test_software_scenario(path):
    sc=FaultScenario.load(path); a=run_fault_loop(sc,False,MemoryNetwork); b=run_fault_loop(sc,True,MemoryNetwork)
    assert metrics(a)['labeled_cycles']==0 and not metrics(a)['network_event_cycles']
    assert not a[4] and not b[4]
    assert len(b[1])==len(b[2]) and [r['tick'] for r in b[1]]==[r['tick'] for r in b[2]]
    assert all(not {'true_gap_m','anomaly','families','kinds','effects','visibility'}&r.keys() for r in b[1])
    if not sc.events: assert a==b
    else: assert metrics(b)['labeled_cycles']>0
    assert b==run_fault_loop(sc,True,MemoryNetwork)

@pytest.mark.parametrize('file,state',[('02_freeze','INCONSISTENT'),('03_bias','INCONSISTENT'),('04_dropout','SINGLE_SOURCE'),('05_delay','SINGLE_SOURCE'),('06_synthetic_value','INCONSISTENT'),('07_duplicate','SINGLE_SOURCE'),('09_low_visibility','SINGLE_SOURCE'),('10_combined','UNAVAILABLE')])
def test_expected_perception(file,state):
    res=run_fault_loop(FaultScenario.load(ROOT/'scenarios/j07'/f'{file}.json'),True,MemoryNetwork)
    assert any(r['fusion_status']==state for r in res[1])

def test_excess_observable():
    res=run_fault_loop(FaultScenario.load(ROOT/'scenarios/j07/08_excess_samples.json'),True,MemoryNetwork)
    assert any(r['camera_message_count']==3 and 'DUPLICATE_OR_OLD' in r['network_events'] for r in res[1])

def test_reference_j06():
    sc=FaultScenario.load(FILES[0]); r=run_fault_loop(sc,False,MemoryNetwork)
    assert summarize(r[0])==summarize(run_can_loop(sc.base,MemoryNetwork)[0])

# These tests intentionally require installed python-can and cantools on the target.
@pytest.mark.parametrize('path',FILES,ids=lambda p:p.stem)
def test_virtual_can_campaign(path):
    sc=FaultScenario.load(path); a=run_fault_loop(sc,False); b=run_fault_loop(sc,True)
    assert not a[4] and not b[4] and not metrics(a)['network_event_cycles']
    assert len(a[3])==4*len(a[1])
    assert metrics(b)['labeled_cycles']>0 if sc.events else a==b
    assert metrics(b)['collision']==metrics(run_fault_loop(sc,True,MemoryNetwork))['collision']
    assert all(r['dlc']==8 for r in b[3])
