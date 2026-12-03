"""J11: orchestrate validated J10 components, without duplicating control algorithms.

Only the default isolated VirtualNetwork is used by the production CLI.
Dependency injection of a network/model is reserved for software tests.
"""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import math
import re
from trustguard.ai.detector import Detector
from trustguard.communication.network import VirtualNetwork
from trustguard.fault_injection.scenarios import FaultScenario
from trustguard.safety.closed_loop import run_supervised, metrics, MODES

ROOT = Path(__file__).resolve().parents[3]
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z')


def checked_name(value):
    if not isinstance(value, str) or not NAME.fullmatch(value):
        raise ValueError('invalid local name')
    return value


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@dataclass(frozen=True)
class SimulationRequest:
    scenario: str
    modes: tuple = MODES
    def __post_init__(self):
        checked_name(self.scenario)
        if not isinstance(self.modes, tuple) or not self.modes or len(set(self.modes)) != len(self.modes) or any(m not in MODES for m in self.modes):
            raise ValueError('modes must be a nonempty unique tuple of A/B/C')


@dataclass(frozen=True)
class RunResult:
    scenario: str
    mode: str
    trajectory: tuple
    decisions: tuple
    can_trace: tuple
    telemetry: tuple
    metrics: dict
    input_sha256: str


def check_run(rows, log, trace, invalid, mode):
    """Check the exported contract; no ground truth enters a control decision."""
    if invalid or not log or len(rows) != len(log)+1:
        raise RuntimeError('invalid frames or row count')
    if rows[-1]['aeb_state'] != 'TERMINAL' or rows[-1]['applied_brake_pct'] is not None:
        raise RuntimeError('missing terminal row')
    telemetry=[]
    for i,(r,d) in enumerate(zip(rows, log)):
        if d['tick'] != i or d['mode'] != mode or not math.isclose(r['time_s'],d['time_s'],abs_tol=1e-8):
            raise RuntimeError('decision/trajectory mismatch')
        if not 0 < r['interval_s'] <= .10000001 or not math.isclose(rows[i+1]['time_s']-r['time_s'],r['interval_s'],abs_tol=1e-8):
            raise RuntimeError('invalid simulation interval')
        if r['collision'] or not 0 <= d['applied_brake_pct'] <= 100 or d['applied_brake_pct'] != r['applied_brake_pct']:
            raise RuntimeError('invalid actuation')
        if not 0 <= d['authorized_brake_pct'] <= 100 or not d['reasons']:
            raise RuntimeError('invalid authorization/log')
        if mode != 'A' and d['applied_brake_pct'] not in (0,d['authorized_brake_pct']):
            raise RuntimeError('applied command not authorized')
        if mode == 'C' and ('AI_UNAVAILABLE' in d['reasons'] or d['ai_score'] is None or not math.isfinite(d['ai_score'])):
            raise RuntimeError('AI inference unavailable: campaign invalid')
        telemetry.append(dict(tick=i,time_s=r['time_s'],mode=mode,
            ego_position_m=r['ego_position_m'],target_position_m=r['target_position_m'],
            ego_speed_kmh=r['ego_speed_kmh'],target_speed_kmh=r['target_speed_kmh'],
            true_gap_m=r['true_gap_m'],radar_distance_m=d['radar_distance_m'],camera_distance_m=d['camera_distance_m'],
            fusion_status=d['fusion_status'],supervisor_state=d['supervisor_state'],source=d['source'],
            ai_score=d['ai_score'],ai_alert=d['ai_alert'],authorized_brake_pct=d['authorized_brake_pct'],
            applied_brake_pct=d['applied_brake_pct'],aeb_state=d['aeb_state'],reasons=d['reasons'],
            network_events=d['network_events'],exposure=d['exposure'],collision=False,terminal=False))
    # Terminal physical sample may be off-grid; no sensor decision at this instant.
    r=rows[-1]; end=dict.fromkeys(telemetry[0]); end.update(time_s=r['time_s'],mode=mode,
        ego_position_m=r['ego_position_m'],target_position_m=r['target_position_m'],ego_speed_kmh=r['ego_speed_kmh'],
        target_speed_kmh=r['target_speed_kmh'],true_gap_m=r['true_gap_m'],collision=r['collision'],terminal=True,aeb_state='TERMINAL')
    telemetry.append(end)
    return tuple(telemetry)


class SimulationService:
    def __init__(self, model_run='j09', *, network_factory=VirtualNetwork, detector=None):
        self.model_run=checked_name(model_run)
        self.network_factory=network_factory
        self.backend='python-can VirtualBus' if network_factory is VirtualNetwork else 'test double (not CAN validation)'
        self._detector=detector
        self.model_sha256=None
        self.model_path=ROOT/'models'/self.model_run/'isolation_forest.joblib'
        self._injected=detector is not None

    def catalog(self):
        return tuple(p.stem for p in sorted((ROOT/'scenarios/j07').glob('*.json')) if p.is_file())

    def _model(self):
        if self._detector is None:
            if not self.model_path.is_file():
                raise FileNotFoundError(f'Trusted local J09 artifact missing: {self.model_path}')
            h=sha256(self.model_path)
            detector=Detector.load(self.model_path)
            if sha256(self.model_path)!=h: raise RuntimeError('model changed while loading')
            self._detector=detector; self.model_sha256=h
        elif not self._injected and sha256(self.model_path)!=self.model_sha256:
            raise RuntimeError('model changed since loading')
        return self._detector

    def input_hashes(self, scenario):
        import json
        if scenario not in self.catalog(): raise ValueError('unknown scenario')
        path=ROOT/'scenarios/j07'/f'{scenario}.json'
        raw=json.loads(path.read_text(encoding='utf-8-sig'))
        base=raw['base']
        if not isinstance(base,str) or '/' in base or '\\' in base or not base.endswith('.json') or Path(base).name!=base:
            raise ValueError('invalid base scenario')
        files=[path,ROOT/'scenarios/j05'/base,ROOT/'configs/can/trustguard.dbc']
        files.extend(sorted((ROOT/'src/trustguard').rglob('*.py')))
        return {p.relative_to(ROOT).as_posix():sha256(p) for p in files}

    def run(self, request):
        if not isinstance(request,SimulationRequest): raise TypeError('expected SimulationRequest')
        before=self.input_hashes(request.scenario)
        scenario=FaultScenario.load(ROOT/'scenarios/j07'/f'{request.scenario}.json')
        if scenario.name!=request.scenario: raise ValueError('scenario name mismatch')
        detector=self._model() if 'C' in request.modes else None
        results={}
        for mode in request.modes:
            raw=run_supervised(scenario,mode,detector if mode=='C' else None,self.network_factory)
            rows,log,trace,invalid=raw
            telemetry=check_run(*raw,mode)
            results[mode]=RunResult(request.scenario,mode,tuple(rows),tuple(log),tuple(trace),telemetry,metrics(raw),before[f'scenarios/j07/{request.scenario}.json'])
        if self.input_hashes(request.scenario)!=before: raise RuntimeError('source inputs changed during simulation')
        if 'C' in request.modes: self._model()  # verify unchanged local artifact
        if 'B' in results and 'C' in results:
            b,c=results['B'],results['C']
            if b.trajectory!=c.trajectory or [d['authorized_brake_pct'] for d in b.decisions]!=[d['authorized_brake_pct'] for d in c.decisions]:
                raise RuntimeError('AI changed physical behavior: independence violation')
        return results
