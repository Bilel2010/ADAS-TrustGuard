from pathlib import Path
import math
import pytest
from trustguard.simulation.dynamics import VehicleSimulator
from trustguard.sensors.perception import SensorConfig, Observation, RadarSensor, CameraSensor
from trustguard.sensors.fusion import FusionConfig, fuse
from trustguard.sensors.scenarios import PerceptionScenario, run_perception

ROOT=Path(__file__).resolve().parents[1]
PATHS=sorted((ROOT/'scenarios/j04').glob('*.json'))

def sample(gap=30): return VehicleSimulator(60,30,gap).sample

def obs(sensor,d=30,q=1,t=0,status='OK'): return Observation(sensor,t,d,q,status)

def test_ideal_radar(): assert RadarSensor(SensorConfig(0)).observe(sample()).distance_m == 30

def test_ideal_camera(): assert CameraSensor(SensorConfig(0)).observe(sample()).distance_m == 30

def test_bias(): assert CameraSensor(SensorConfig(0,bias_m=3)).observe(sample()).distance_m == 33

def test_negative_distance_clipped(): assert RadarSensor(SensorConfig(0,bias_m=-30)).observe(sample(5)).distance_m == 0

def test_upper_range_clipped(): assert RadarSensor(SensorConfig(0,bias_m=30,max_range_m=40)).observe(sample()).distance_m == 40

def test_range_boundary(): assert RadarSensor(SensorConfig(0,max_range_m=30)).observe(sample()).available

def test_out_of_range():
    x=CameraSensor(SensorConfig(0,max_range_m=20)).observe(sample())
    assert (x.distance_m,x.quality,x.status)==(None,0,'OUT_OF_RANGE')

def test_dropout(): assert RadarSensor(SensorConfig(0,dropout_probability=1)).observe(sample()).distance_m is None

def test_no_dropout(): assert RadarSensor(SensorConfig(0,dropout_probability=0)).observe(sample()).available

def test_seed_reproducibility():
    a,b=RadarSensor(seed=12),RadarSensor(seed=12)
    assert [a.observe(sample()) for _ in range(10)]==[b.observe(sample()) for _ in range(10)]

def test_noise_nonconstant():
    a=RadarSensor(seed=12); assert len({a.observe(sample()).distance_m for _ in range(20)})>1

def test_camera_noise_increases_with_low_visibility():
    a,b=CameraSensor(seed=9),CameraSensor(seed=9)
    x=a.observe(sample(),1).distance_m-30; y=b.observe(sample(),.2).distance_m-30
    assert y==pytest.approx(x*4.2)

def test_radar_visibility_invariant(): assert RadarSensor(seed=9).observe(sample(),.2)==RadarSensor(seed=9).observe(sample(),1)

def test_camera_declared_quality(): assert CameraSensor().observe(sample(),.2).quality==.2

def test_observation_no_truth(): assert set(vars(RadarSensor().observe(sample())))=={'sensor','time_s','distance_m','quality','status'}

def test_timestamp():
    sim=VehicleSimulator(60,30,30); s=sim.step(); assert RadarSensor().observe(s).time_s==s.time_s

@pytest.mark.parametrize('kw',[{'noise_std_m':-1},{'noise_std_m':float('nan')},{'noise_std_m':0,'bias_m':31},{'noise_std_m':0,'max_range_m':0},{'noise_std_m':0,'dropout_probability':1.1}])
def test_invalid_config(kw):
    with pytest.raises(ValueError): SensorConfig(**kw)

def test_invalid_visibility():
    with pytest.raises(ValueError): RadarSensor().observe(sample(),1.1)

def test_invalid_observation():
    with pytest.raises(ValueError): obs('camera',None)

def test_missing_not_zero():
    with pytest.raises(ValueError): obs('camera',0,0,status='DROPOUT')

def test_weighted_fusion():
    f=fuse(obs('radar',30.5),obs('camera',29.2)); assert f.distance_m==pytest.approx(30.11); assert f.status=='NORMAL'

def test_disagreement_boundary(): assert fuse(obs('radar',30),obs('camera',35)).status=='NORMAL'

def test_disagreement_abstention():
    f=fuse(obs('radar',30),obs('camera',35.01)); assert f.status=='INCONSISTENT' and f.distance_m is None and 'DISAGREEMENT' in f.reasons

def test_low_quality_abstention():
    f=fuse(obs('radar'),obs('camera',30,.2)); assert f.status=='SINGLE_SOURCE' and f.distance_m is None and 'camera:LOW_QUALITY' in f.reasons

def test_quality_boundary(): assert fuse(obs('radar'),obs('camera',30,.5)).status=='NORMAL'

def test_single_missing():
    f=fuse(obs('radar'),obs('camera',None,0,status='DROPOUT')); assert f.status=='SINGLE_SOURCE' and f.distance_m is None

def test_both_missing():
    f=fuse(obs('radar',None,0,status='DROPOUT'),obs('camera',None,0,status='OUT_OF_RANGE')); assert f.status=='UNAVAILABLE' and f.distance_m is None

def test_time_mismatch():
    with pytest.raises(ValueError): fuse(obs('radar'),obs('camera',t=.1))

def test_sensor_order():
    with pytest.raises(ValueError): fuse(obs('camera'),obs('radar'))

def test_invalid_fusion_weight():
    with pytest.raises(ValueError): FusionConfig(radar_weight=1.1)

@pytest.mark.parametrize('path',PATHS,ids=lambda p:p.stem)
def test_scenario_reproducibility(path):
    s=PerceptionScenario.load(path); a=run_perception(s); b=run_perception(s)
    assert a==b and len(a)>1
    assert all(r['fused_distance_m'] is None for r in a if r['fusion_status']!='NORMAL')
    assert all(r['fused_distance_m'] is not None for r in a if r['fusion_status']=='NORMAL')

def test_ideal_scenario():
    rows=run_perception(PerceptionScenario.load(PATHS[0])); assert all(r['fused_distance_m']==pytest.approx(r['true_gap_m']) for r in rows)

def test_visibility_scenario():
    rows=run_perception(PerceptionScenario.load(PATHS[2])); assert all(r['fusion_status']=='SINGLE_SOURCE' and r['fused_distance_m'] is None for r in rows)

def test_bias_scenario(): assert {r['fusion_status'] for r in run_perception(PerceptionScenario.load(PATHS[4]))}=={'INCONSISTENT'}

def test_range_scenario(): assert {r['fusion_status'] for r in run_perception(PerceptionScenario.load(PATHS[5]))}=={'NORMAL','SINGLE_SOURCE','UNAVAILABLE'}

def test_both_unavailable_scenario(): assert {r['fusion_status'] for r in run_perception(PerceptionScenario.load(PATHS[6]))}=={'UNAVAILABLE'}
