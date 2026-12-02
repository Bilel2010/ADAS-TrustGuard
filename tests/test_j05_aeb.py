import math
from pathlib import Path
import pytest
from trustguard.adas.controller import AEBController,AEBConfig,time_to_collision,stopping_distance
from trustguard.adas.scenarios import AEBScenario,run_closed_loop,summarize
from trustguard.sensors.fusion import FusionResult

ROOT=Path(__file__).resolve().parents[1]

def obs(t,d,status='NORMAL'):
    return FusionResult(t,d,0. if d is not None else None,status,())

@pytest.mark.parametrize('d,c,expected',[(30,10,3),(20,5,4),(20,0,math.inf),(20,-3,math.inf),(0,0,0),(0,10,0),(0,-2,0)])
def test_tc08_ttc(d,c,expected):
    assert time_to_collision(d,c)==expected

@pytest.mark.parametrize('d,c',[(-1,3),(math.nan,3),(3,math.inf)])
def test_invalid_ttc(d,c):
    with pytest.raises(ValueError): time_to_collision(d,c)

def test_stopping_distance():
    assert stopping_distance(60/3.6)==pytest.approx(28.148148148)

def test_zero_speed_stopping_distance():
    assert stopping_distance(0)==0

def test_initialization():
    assert AEBController().decide(obs(0,20),10).state=='INITIALIZING'

def test_closing_estimation():
    a=AEBController(); a.decide(obs(0,40),10)
    r=a.decide(obs(.1,39),10)
    assert r.closing_speed_mps==pytest.approx(10)
    assert r.ttc_s==pytest.approx(3.9)

def test_warning_no_brake():
    a=AEBController(); a.decide(obs(0,26),10)
    r=a.decide(obs(.1,25),10)
    assert r.state=='WARNING' and r.brake_pct==0

def test_brake_ttc():
    a=AEBController(); a.decide(obs(0,11),10)
    r=a.decide(obs(.1,10),10)
    assert r.state=='BRAKING' and r.brake_pct==100

def test_brake_envelope_before_ttc():
    a=AEBController(); a.decide(obs(0,29+60/36),60/3.6)
    r=a.decide(obs(.1,29),60/3.6)
    assert r.ttc_s>1.5 and r.state=='BRAKING'

@pytest.mark.parametrize('distances',[(20,21),(20,20),(20,19.99)])
def test_no_closing_no_brake(distances):
    a=AEBController(); a.decide(obs(0,distances[0]),10)
    r=a.decide(obs(.1,distances[1]),10)
    assert r.state=='NORMAL' and r.brake_pct==0 and r.ttc_s==math.inf

def test_zero_gap():
    r=AEBController().decide(obs(0,0),10)
    assert r.ttc_s==0 and r.brake_pct==100

def test_stationary_no_brake():
    assert AEBController().decide(obs(0,0),0).brake_pct==0

@pytest.mark.parametrize('status',['UNAVAILABLE','SINGLE_SOURCE','INCONSISTENT'])
def test_missing_clears_history(status):
    a=AEBController(); a.decide(obs(0,11),10); assert a.decide(obs(.1,10),10).brake_pct==100
    r=a.decide(obs(.2,None,status),10)
    assert r.state=='UNAVAILABLE' and r.ttc_s is None and r.brake_pct==0
    assert a.decide(obs(.3,8),10).state=='INITIALIZING'

def test_timestamp_gap_clears_history():
    a=AEBController(); a.decide(obs(0,20),10)
    assert a.decide(obs(.3,17),10).state=='INITIALIZING'

@pytest.mark.parametrize('t',[0,-.1])
def test_bad_timestamp(t):
    a=AEBController(); a.decide(obs(0,20),10)
    with pytest.raises(ValueError): a.decide(obs(t,20),10)

@pytest.mark.parametrize('kwargs',[{'history_size':1},{'warning_ttc_s':1},{'distance_margin_m':-1},{'closing_deadband_mps':3}])
def test_invalid_config(kwargs):
    with pytest.raises(ValueError): AEBConfig(**kwargs)

CASES=[('01_stationary_target',True,False,True),('02_moving_target',True,False,True),('03_no_closing',False,False,False),('04_target_braking',True,False,True),('05_insufficient_gap',True,True,True),('06_nominal_noise',True,False,True),('07_low_visibility',True,True,False),('08_equal_speed',False,False,False)]
@pytest.mark.parametrize('name,off,on,brake',CASES)
def test_paired_scenarios(name,off,on,brake):
    s=AEBScenario.load(ROOT/'scenarios'/'j05'/f'{name}.json')
    a,b=run_closed_loop(s,False),run_closed_loop(s,True)
    sa,sb=summarize(a),summarize(b)
    assert sa['collision']==off and sb['collision']==on
    assert sa['brake_cycles']==0 and bool(sb['brake_cycles'])==brake
    assert all(0<=r['applied_brake_pct']<=100 for r in b[:-1])
    assert b[-1]['aeb_state']=='TERMINAL' and b[-1]['interval_s']==0
    assert a[0]['true_gap_m']==b[0]['true_gap_m']

def test_noise_reproducibility():
    s=AEBScenario.load(ROOT/'scenarios/j05/06_nominal_noise.json')
    assert run_closed_loop(s)==run_closed_loop(s)

def test_insufficient_gap_reduces_impact_speed():
    s=AEBScenario.load(ROOT/'scenarios/j05/05_insufficient_gap.json')
    assert summarize(run_closed_loop(s))['impact_ego_speed_kmh']<summarize(run_closed_loop(s,False))['impact_ego_speed_kmh']

def test_closed_loop_commands_change_plant():
    s=AEBScenario.load(ROOT/'scenarios/j05/01_stationary_target.json')
    rows=run_closed_loop(s)
    i=next(i for i,r in enumerate(rows) if r['applied_brake_pct']==100)
    assert rows[i+1]['ego_speed_mps']==pytest.approx(rows[i]['ego_speed_mps']-.6)
    assert rows[i+1]['brake_pct']==100 # J03 sample records previous applied command

def test_low_visibility_unavailable():
    s=AEBScenario.load(ROOT/'scenarios/j05/07_low_visibility.json')
    rows=run_closed_loop(s)
    assert all(r['aeb_state']=='UNAVAILABLE' and r['fused_distance_m'] is None for r in rows[:-1])
