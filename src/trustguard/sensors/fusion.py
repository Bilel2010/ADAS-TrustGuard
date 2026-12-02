"""Conservative nominal fusion. Not a safety supervisor or fault classifier."""
from dataclasses import dataclass
import math
from trustguard.simulation.dynamics import bounded
from .perception import Observation


@dataclass(frozen=True)
class FusionConfig:
    radar_weight: float = .7
    max_disagreement_m: float = 5.
    min_quality: float = .5

    def __post_init__(self):
        bounded(self.radar_weight, 0, 1, 'radar_weight')
        bounded(self.max_disagreement_m, 0, 100, 'max_disagreement_m')
        bounded(self.min_quality, 0, 1, 'min_quality')


@dataclass(frozen=True)
class FusionResult:
    time_s: float
    distance_m: float | None
    disagreement_m: float | None
    status: str
    reasons: tuple[str, ...]


def fuse(radar: Observation, camera: Observation, config=FusionConfig()):
    """Uses only observations, never true distance, scenario or visibility."""
    if radar.sensor != 'radar' or camera.sensor != 'camera':
        raise ValueError('radar and camera observations required in order')
    if not math.isclose(radar.time_s, camera.time_s, rel_tol=0, abs_tol=1e-9):
        raise ValueError('observations must have same simulation timestamp')
    reasons = []
    valid = []
    for obs in (radar, camera):
        if not obs.available:
            reasons.append(f'{obs.sensor}:{obs.status}')
        elif obs.quality < config.min_quality:
            reasons.append(f'{obs.sensor}:LOW_QUALITY')
        else:
            valid.append(obs)
    delta = abs(radar.distance_m-camera.distance_m) if radar.available and camera.available else None
    if delta is not None and delta > config.max_disagreement_m:
        reasons.append('DISAGREEMENT')
    if len(valid) < 2:
        status = 'UNAVAILABLE' if not valid else 'SINGLE_SOURCE'
    elif 'DISAGREEMENT' in reasons:
        status = 'INCONSISTENT'
    else:
        w = config.radar_weight
        return FusionResult(radar.time_s, w*radar.distance_m + (1-w)*camera.distance_m, delta, 'NORMAL', ())
    # No automatic selection: J10 must perform independent checks first.
    return FusionResult(radar.time_s, None, delta, status, tuple(reasons))
