"""Reproducible scenario runner; commands are scripted, not autonomous."""
from dataclasses import dataclass
import json
import math
from pathlib import Path
from .dynamics import VehicleSimulator, DT, bounded, finite, MAX_ACCEL, MAX_BRAKE


def ticks(seconds, name):
    seconds = finite(seconds, name)
    n = round(seconds/DT)
    if seconds < 0 or not math.isclose(seconds, n*DT, rel_tol=0, abs_tol=1e-9):
        raise ValueError(f'{name} must be a nonnegative multiple of 0.1 s')
    return n


@dataclass(frozen=True)
class Command:
    start_tick: int
    brake_pct: float
    ego_accel_mps2: float
    target_accel_mps2: float


@dataclass(frozen=True)
class Scenario:
    name: str
    ego_speed_kmh: float
    target_speed_kmh: float
    initial_gap_m: float
    duration_ticks: int
    commands: tuple[Command, ...]

    @classmethod
    def from_dict(cls, data):
        name = data['name']
        if not isinstance(name, str) or not name.strip():
            raise ValueError('name required')
        e, t, gap = (data[k] for k in ('ego_speed_kmh','target_speed_kmh','initial_gap_m'))
        VehicleSimulator(e,t,gap)
        duration = ticks(data['duration_s'], 'duration_s')
        if not 1 <= duration <= 6000:
            raise ValueError('duration must be 0.1 to 600 s')
        commands = []
        for item in data['commands']:
            start = ticks(item['start_s'], 'start_s')
            b = bounded(item.get('brake_pct',0),0,100,'brake_pct')
            a = bounded(item.get('ego_accel_mps2',0),0,MAX_ACCEL,'ego_accel_mps2')
            ta = bounded(item.get('target_accel_mps2',0),-MAX_BRAKE,MAX_ACCEL,'target_accel_mps2')
            if b and a:
                raise ValueError('simultaneous throttle and brake not supported')
            if start >= duration or (commands and start <= commands[-1].start_tick):
                raise ValueError('command starts must increase and precede duration')
            commands.append(Command(start,b,a,ta))
        if not commands or commands[0].start_tick != 0:
            raise ValueError('first command must start at 0 s')
        return cls(name,e,t,gap,duration,tuple(commands))

    @classmethod
    def load(cls, path):
        return cls.from_dict(json.loads(Path(path).read_text(encoding='utf-8-sig')))


def run_scenario(scenario):
    sim = VehicleSimulator(scenario.ego_speed_kmh, scenario.target_speed_kmh, scenario.initial_gap_m)
    samples = [sim.sample]
    idx = 0
    for tick in range(scenario.duration_ticks):
        if idx+1 < len(scenario.commands) and scenario.commands[idx+1].start_tick == tick:
            idx += 1
        c = scenario.commands[idx]
        samples.append(sim.step(c.brake_pct,c.ego_accel_mps2,c.target_accel_mps2))
        if samples[-1].collision:
            break
    return samples
