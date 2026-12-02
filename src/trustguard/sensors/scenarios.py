"""Run J04 perception on a scripted J03 trajectory; evaluation is separate."""
from dataclasses import dataclass
import json
from pathlib import Path
from trustguard.simulation.dynamics import bounded
from trustguard.simulation.scenarios import Scenario, run_scenario
from .perception import SensorConfig, RadarSensor, CameraSensor
from .fusion import FusionConfig, fuse


@dataclass(frozen=True)
class PerceptionScenario:
    name: str
    dynamics: Scenario
    seed: int
    visibility: float
    radar: SensorConfig
    camera: SensorConfig
    fusion: FusionConfig

    @classmethod
    def load(cls, path):
        path = Path(path)
        data = json.loads(path.read_text(encoding='utf-8-sig'))
        name = data['name']
        if not isinstance(name, str) or not name.strip():
            raise ValueError('name required')
        filename = data['dynamics_file']
        if not isinstance(filename, str) or Path(filename).name != filename or not filename.endswith('.json') or '/' in filename or '\\' in filename:
            raise ValueError('dynamics_file must be a J03 JSON basename')
        seed = data['seed']
        if type(seed) is not int or seed < 0:
            raise ValueError('seed must be a nonnegative integer')
        return cls(name, Scenario.load(path.parent.parent/'j03'/filename), seed,
                   bounded(data['visibility'],0,1,'visibility'), SensorConfig(**data['radar']),
                   SensorConfig(**data['camera']), FusionConfig(**data.get('fusion',{})))


def run_perception(scenario):
    radar = RadarSensor(scenario.radar, scenario.seed*2)
    camera = CameraSensor(scenario.camera, scenario.seed*2+1)
    rows = []
    for sample in run_scenario(scenario.dynamics):
        r = radar.observe(sample, scenario.visibility)
        c = camera.observe(sample, scenario.visibility)
        f = fuse(r,c,scenario.fusion)
        rows.append(dict(time_s=sample.time_s, true_gap_m=sample.gap_m,
                         radar_distance_m=r.distance_m, radar_quality=r.quality, radar_status=r.status,
                         camera_distance_m=c.distance_m, camera_quality=c.quality, camera_status=c.status,
                         fused_distance_m=f.distance_m, disagreement_m=f.disagreement_m,
                         fusion_status=f.status, reasons=';'.join(f.reasons), collision=sample.collision))
    return rows
