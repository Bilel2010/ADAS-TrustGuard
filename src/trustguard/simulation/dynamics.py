"""Deterministic longitudinal kinematics (SI units), academic only."""
from dataclasses import dataclass
import math

MAX_SPEED = 60 / 3.6
MAX_ACCEL = 2.0
MAX_BRAKE = 6.0
DT = 0.1
EPS = 1e-10


def finite(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f'{name} must be a finite number')
    return float(value)


def bounded(value, lo, hi, name):
    value = finite(value, name)
    if not lo <= value <= hi:
        raise ValueError(f'{name} must be in [{lo}, {hi}]')
    return value


@dataclass(frozen=True)
class VehicleState:
    position_m: float
    speed_mps: float

    def __post_init__(self):
        finite(self.position_m, 'position_m')
        bounded(self.speed_mps, 0, MAX_SPEED, 'speed_mps')

    @property
    def speed_kmh(self):
        return self.speed_mps * 3.6


class EgoVehicle(VehicleState):
    """Position refers to front bumper."""


class TargetVehicle(VehicleState):
    """Position refers to rear bumper."""


def saturation_time(speed, acceleration):
    if acceleration > 0:
        return (MAX_SPEED - speed) / acceleration
    if acceleration < 0:
        return -speed / acceleration
    return math.inf


def advance(state, acceleration, duration):
    """Exact piecewise solution with speed clamped to [0, MAX_SPEED]."""
    a = bounded(acceleration, -MAX_BRAKE, MAX_ACCEL, 'acceleration')
    dt = finite(duration, 'duration')
    if dt < 0:
        raise ValueError('duration must be non-negative')
    t = min(dt, max(0.0, saturation_time(state.speed_mps, a)))
    v = min(MAX_SPEED, max(0.0, state.speed_mps + a*t))
    x = state.position_m + state.speed_mps*t + 0.5*a*t*t + v*(dt-t)
    return type(state)(x, v)


def first_contact(ego, target, ego_a, target_a, dt):
    """Earliest contact within a step, including touch/recede inside it.

    Split at speed saturation times and relative-distance extrema; on each
    monotone interval find the first zero by bisection. No post-impact model.
    """
    def gap(t):
        return advance(target, target_a, t).position_m - advance(ego, ego_a, t).position_m

    if gap(0) <= EPS:
        return 0.0
    cuts = sorted({0.0, dt, *(t for t in (saturation_time(ego.speed_mps, ego_a), saturation_time(target.speed_mps, target_a)) if 0 < t < dt)})
    extra = []
    for lo, hi in zip(cuts, cuts[1:]):
        def slope(t):
            return advance(target, target_a, t).speed_mps - advance(ego, ego_a, t).speed_mps
        s0, s1 = slope(lo), slope(hi)
        if s0*s1 < 0:
            extra.append(lo - s0*(hi-lo)/(s1-s0))
    cuts = sorted(set(cuts + extra))
    for lo, hi in zip(cuts, cuts[1:]):
        if gap(lo) <= EPS:
            return lo
        if gap(hi) > EPS:
            continue
        # A near-zero minimum (tangential contact) is treated as contact.
        if gap(hi) > 0:
            return hi
        for _ in range(60):
            mid = (lo+hi)/2
            if gap(mid) > 0:
                lo = mid
            else:
                hi = mid
        return hi
    return None


@dataclass(frozen=True)
class Sample:
    time_s: float
    ego: EgoVehicle
    target: TargetVehicle
    brake_pct: float = 0.0
    ego_requested_accel_mps2: float = 0.0
    target_requested_accel_mps2: float = 0.0
    collision: bool = False

    @property
    def gap_m(self):
        return max(0.0, self.target.position_m - self.ego.position_m)

    @property
    def closing_speed_mps(self):
        return self.ego.speed_mps - self.target.speed_mps

    def as_row(self):
        return dict(time_s=self.time_s, ego_position_m=self.ego.position_m,
                    target_position_m=self.target.position_m, ego_speed_mps=self.ego.speed_mps,
                    target_speed_mps=self.target.speed_mps, ego_speed_kmh=self.ego.speed_kmh,
                    target_speed_kmh=self.target.speed_kmh, true_gap_m=self.gap_m,
                    closing_speed_mps=self.closing_speed_mps, brake_pct=self.brake_pct,
                    ego_requested_accel_mps2=self.ego_requested_accel_mps2,
                    target_requested_accel_mps2=self.target_requested_accel_mps2, collision=self.collision)


class VehicleSimulator:
    """Plant only: caller provides commands, no AEB, sensor or AI logic."""
    def __init__(self, ego_speed_kmh, target_speed_kmh, initial_gap_m):
        e = bounded(ego_speed_kmh, 0, 60, 'ego_speed_kmh') / 3.6
        t = bounded(target_speed_kmh, 0, 60, 'target_speed_kmh') / 3.6
        gap = bounded(initial_gap_m, 5, 100, 'initial_gap_m')
        self._sample = Sample(0., EgoVehicle(0., e), TargetVehicle(gap, t))
        self._ticks = 0

    @property
    def sample(self):
        return self._sample

    def step(self, brake_pct=0., ego_accel_mps2=0., target_accel_mps2=0.):
        brake = bounded(brake_pct, 0, 100, 'brake_pct')
        throttle = bounded(ego_accel_mps2, 0, MAX_ACCEL, 'ego_accel_mps2')
        ta = bounded(target_accel_mps2, -MAX_BRAKE, MAX_ACCEL, 'target_accel_mps2')
        if brake > 0 and throttle > 0:
            raise ValueError('simultaneous throttle and brake not supported')
        prev = self.sample
        if prev.collision:
            raise RuntimeError('simulation ended at first contact')
        ea = -MAX_BRAKE*brake/100 if brake else throttle
        contact = first_contact(prev.ego, prev.target, ea, ta, DT)
        dt = DT if contact is None else contact
        ego = advance(prev.ego, ea, dt)
        target = advance(prev.target, ta, dt)
        self._ticks += 1
        time = self._ticks*DT if contact is None else prev.time_s + dt
        self._sample = Sample(time, ego, target, brake, ea, ta, contact is not None)
        return self._sample
