"""Synthetic range sensors. Ground truth is used only inside the sensor model."""
from dataclasses import dataclass
import math
import random
from trustguard.simulation.dynamics import finite, bounded, Sample


@dataclass(frozen=True)
class SensorConfig:
    noise_std_m: float
    bias_m: float = 0.0
    max_range_m: float = 120.0
    dropout_probability: float = 0.0

    def __post_init__(self):
        bounded(self.noise_std_m, 0, 20, 'noise_std_m')
        bounded(self.bias_m, -30, 30, 'bias_m')
        bounded(self.max_range_m, 1, 500, 'max_range_m')
        bounded(self.dropout_probability, 0, 1, 'dropout_probability')


@dataclass(frozen=True)
class Observation:
    sensor: str
    time_s: float
    distance_m: float | None
    quality: float
    status: str

    def __post_init__(self):
        if self.sensor not in ('radar', 'camera'):
            raise ValueError('unknown sensor')
        if finite(self.time_s, 'time_s') < 0:
            raise ValueError('negative time')
        bounded(self.quality, 0, 1, 'quality')
        if self.status not in ('OK', 'OUT_OF_RANGE', 'DROPOUT'):
            raise ValueError('unknown observation status')
        if self.status == 'OK':
            if self.distance_m is None or finite(self.distance_m, 'distance_m') < 0:
                raise ValueError('OK requires nonnegative finite distance')
        elif self.distance_m is not None or self.quality != 0:
            raise ValueError('missing observation requires None and quality zero')

    @property
    def available(self):
        return self.status == 'OK'


class VirtualSensor:
    def __init__(self, sensor, config, seed):
        if sensor not in ('radar', 'camera'):
            raise ValueError('unknown sensor')
        if not isinstance(config, SensorConfig):
            raise TypeError('SensorConfig required')
        if type(seed) is not int or seed < 0:
            raise ValueError('seed must be nonnegative integer')
        self.sensor = sensor
        self.config = config
        self.rng = random.Random(seed)

    def observe(self, sample: Sample, visibility=1.0):
        visibility = bounded(visibility, 0, 1, 'visibility')
        gap = sample.gap_m
        cfg = self.config
        # Toy internal diagnostic proxy, not an independently validated estimate.
        # Radar unaffected by visibility in this simplified model only.
        quality = 1.0 if self.sensor == 'radar' else visibility
        sigma = cfg.noise_std_m * (1 if self.sensor == 'radar' else 1 + 4*(1-visibility))
        # Consume both random draws each sample for repeatable comparison.
        missing = self.rng.random() < cfg.dropout_probability
        noise = self.rng.gauss(0, sigma)
        if gap > cfg.max_range_m:
            return Observation(self.sensor, sample.time_s, None, 0., 'OUT_OF_RANGE')
        if missing:
            return Observation(self.sensor, sample.time_s, None, 0., 'DROPOUT')
        distance = min(cfg.max_range_m, max(0., gap + cfg.bias_m + noise))
        return Observation(self.sensor, sample.time_s, distance, quality, 'OK')


class RadarSensor(VirtualSensor):
    def __init__(self, config=None, seed=0):
        super().__init__('radar', config if config is not None else SensorConfig(.3), seed)


class CameraSensor(VirtualSensor):
    def __init__(self, config=None, seed=1):
        super().__init__('camera', config if config is not None else SensorConfig(.8, max_range_m=100), seed)
