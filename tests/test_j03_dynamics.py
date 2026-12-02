import math
from pathlib import Path
import pytest
from trustguard.simulation.dynamics import (EgoVehicle, TargetVehicle, VehicleSimulator, advance, first_contact, MAX_SPEED, DT)
from trustguard.simulation.scenarios import Scenario, run_scenario

ROOT = Path(__file__).resolve().parents[1]


def scenario(stem):
    return run_scenario(Scenario.load(ROOT/'scenarios'/'j03'/f'{stem}.json'))


def test_initial_geometry():
    s = VehicleSimulator(60,30,40).sample
    assert s.ego.position_m == 0 and s.target.position_m == 40
    assert s.gap_m == 40 and s.closing_speed_mps == pytest.approx(30/3.6)


def test_constant_speed():
    s = scenario('01_constant_speed')[-1]
    assert s.time_s == 4 and s.ego.position_m == pytest.approx(60/3.6*4)
    assert s.gap_m == pytest.approx(60-30/3.6*4) and not s.collision


def test_acceleration_exact():
    s=advance(EgoVehicle(0,0),2,2)
    assert s.position_m == pytest.approx(4) and s.speed_mps == pytest.approx(4)


def test_speed_cap_midstep():
    s=advance(EgoVehicle(0,MAX_SPEED-.1),2,.1)
    assert s.speed_mps == MAX_SPEED
    assert s.position_m == pytest.approx(MAX_SPEED*.1-.0025)


def test_stop_midstep():
    s=advance(EgoVehicle(0,.3),-6,.1)
    assert s.speed_mps == 0 and s.position_m == pytest.approx(.0075)


def test_stopped_vehicle_does_not_reverse():
    assert advance(EgoVehicle(3,0),-6,5) == EgoVehicle(3,0)


def test_full_brake_analytic_distance():
    ss = scenario('03_full_braking')
    assert not ss[-1].collision and ss[-1].ego.speed_mps == 0
    assert ss[-1].ego.position_m == pytest.approx(MAX_SPEED**2/12)
    assert ss[-1].gap_m == pytest.approx(40-MAX_SPEED**2/12)
    assert all(a.ego.position_m <= b.ego.position_m for a,b in zip(ss,ss[1:]))


def test_delayed_braking_contact():
    s = scenario('04_delayed_braking')[-1]
    assert s.collision and s.gap_m == pytest.approx(0,abs=1e-8)
    # 2 s coast then solve 55 = v*2 + v*t - 3*t**2.
    t=(MAX_SPEED-math.sqrt(MAX_SPEED**2-12*(55-2*MAX_SPEED)))/6
    assert s.time_s == pytest.approx(2+t)


def test_contact_at_exact_time():
    s=scenario('05_collision')[-1]
    assert s.collision and s.time_s == pytest.approx(1.2) and s.gap_m == pytest.approx(0,abs=1e-8)


def test_contact_inside_step():
    sim=VehicleSimulator(60,0,5.5)
    for _ in range(4):
        if not sim.sample.collision: sim.step()
    assert sim.sample.collision and sim.sample.time_s == pytest.approx(.33)
    with pytest.raises(RuntimeError): sim.step()


def test_tangent_contact_not_missed():
    # Relative gap = 0.005 - 0.2*t + 2*t**2, zero at t=.05.
    e=EgoVehicle(0,5.2); t=TargetVehicle(.005,5)
    assert first_contact(e,t,-4,0,.1) == pytest.approx(.05,abs=1e-7)


def test_cross_and_recede_not_missed():
    # Both endpoints positive, intermediate overlap.
    e=EgoVehicle(0,5.2); t=TargetVehicle(.004,5)
    c=first_contact(e,t,-4,0,.1)
    assert c is not None and 0<c<.05


def test_no_closing():
    s=scenario('07_no_closing')[-1]
    assert not s.collision and s.gap_m == pytest.approx(20+30/3.6*5)


def test_target_braking():
    ss=scenario('06_target_braking')
    assert ss[10].target.speed_mps == pytest.approx(40/3.6-4)
    assert all(s.target.speed_mps >= 0 for s in ss)
    assert not ss[-1].collision


def test_acceleration_scenario_speed_limit():
    ss=scenario('02_acceleration')
    assert ss[-1].ego.speed_mps == pytest.approx(MAX_SPEED)
    assert all(0<=s.ego.speed_mps<=MAX_SPEED for s in ss)


def test_partial_brake():
    s=VehicleSimulator(36,0,50).step(brake_pct=50)
    assert s.ego.speed_mps == pytest.approx(9.7)
    assert s.ego_requested_accel_mps2 == -3


def test_reproducibility():
    assert scenario('06_target_braking') == scenario('06_target_braking')


def test_nominal_time_grid_and_rows():
    ss=scenario('01_constant_speed')
    assert len(ss)==41
    for i,s in enumerate(ss):
        assert s.time_s == i*DT
        row=s.as_row(); assert row['true_gap_m'] == s.gap_m and row['collision'] is False


@pytest.mark.parametrize('args',[(61,0,40),(-1,0,40),(0,61,40),(0,0,4),(0,0,101),(float('nan'),0,40)])
def test_invalid_initial_conditions(args):
    with pytest.raises(ValueError): VehicleSimulator(*args)


@pytest.mark.parametrize('kwargs',[dict(brake_pct=101),dict(brake_pct=-1),dict(ego_accel_mps2=3),dict(target_accel_mps2=-7),dict(brake_pct=10,ego_accel_mps2=1),dict(brake_pct=float('inf'))])
def test_invalid_command_no_mutation(kwargs):
    sim=VehicleSimulator(30,0,40); before=sim.sample
    with pytest.raises(ValueError): sim.step(**kwargs)
    assert sim.sample == before


@pytest.mark.parametrize('commands',[[dict(start_s=.05)], [dict(start_s=.1)], [dict(start_s=0),dict(start_s=0)], [dict(start_s=0),dict(start_s=1)]])
def test_invalid_schedule(commands):
    with pytest.raises(ValueError): Scenario.from_dict(dict(name='bad',ego_speed_kmh=10,target_speed_kmh=0,initial_gap_m=40,duration_s=1,commands=commands))
