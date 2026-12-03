import csv
import json
from pathlib import Path
import pytest
from trustguard.system.service import SimulationService,SimulationRequest,checked_name,check_run
from trustguard.system.export import campaign,verify_bundle
from trustguard.safety.closed_loop import run_supervised
from trustguard.fault_injection.scenarios import FaultScenario
from test_j07_faults import MemoryNetwork
from test_j10_supervisor import FixedDetector,FailedDetector

ROOT=Path(__file__).resolve().parents[1]
SCENARIOS=tuple(p.stem for p in sorted((ROOT/'scenarios/j07').glob('*.json')))

def service(detector=None): return SimulationService(network_factory=MemoryNetwork,detector=detector or FixedDetector(.9))

@pytest.mark.parametrize('name',['../a','a/b','a\\b','', '.', 'a b','a'*65])
def test_bad_name(name):
    with pytest.raises(ValueError): checked_name(name)

@pytest.mark.parametrize('modes',[(),('D',),('A','A'),['A']])
def test_bad_modes(modes):
    with pytest.raises(ValueError): SimulationRequest('01_nominal',modes)

def test_catalog(): assert service().catalog()==SCENARIOS and len(SCENARIOS)==11

def test_unknown():
    with pytest.raises(ValueError): service().run(SimulationRequest('unknown'))

def test_no_model_needed_for_a_b():
    s=SimulationService('missing_test_artifact',network_factory=MemoryNetwork)
    assert set(s.run(SimulationRequest('01_nominal',('A','B'))))=={'A','B'}
    assert s.model_sha256 is None

def test_missing_model():
    with pytest.raises(FileNotFoundError): SimulationService('missing_test_artifact',network_factory=MemoryNetwork).run(SimulationRequest('01_nominal',('C',)))

@pytest.mark.parametrize('scenario',SCENARIOS)
def test_integrated_scenario(scenario):
    s=service(); runs=s.run(SimulationRequest(scenario)); sc=FaultScenario.load(ROOT/'scenarios/j07'/f'{scenario}.json')
    for mode,r in runs.items():
        assert list(r.trajectory)==run_supervised(sc,mode,FixedDetector(.9) if mode=='C' else None,MemoryNetwork)[0]
        assert len(r.telemetry)==len(r.decisions)+1 and r.telemetry[-1]['terminal']
        assert r.telemetry[-1]['ai_score'] is None and r.telemetry[-1]['authorized_brake_pct'] is None
        assert r.metrics['cycles']==len(r.decisions) and r.metrics['frames']==len(r.can_trace)
    assert runs['B'].trajectory==runs['C'].trajectory

def test_repeated_runs():
    s=service(); req=SimulationRequest('02_freeze',('B','C')); assert s.run(req)==s.run(req)

def test_mode_order():
    s=service(); a=s.run(SimulationRequest('09_low_visibility',('A','B','C'))); b=s.run(SimulationRequest('09_low_visibility',('C','B','A'))); assert a==b

def test_inference_failure():
    with pytest.raises(RuntimeError,match='AI inference'): service(FailedDetector()).run(SimulationRequest('01_nominal',('C',)))

def test_report_bundle(tmp_path):
    out=tmp_path/'report'; summary=campaign(service(),['01_nominal'],('A','B','C'),out,lambda _:None)
    assert len(list(out.iterdir()))==14 and verify_bundle(out)==summary
    assert summary['backend'].startswith('test double') and summary['model_sha256'] is None
    with (out/'01_nominal_C_telemetry.csv').open() as f: rows=list(csv.DictReader(f))
    assert rows[-1]['terminal']=='True' and rows[-1]['ai_score']==''

def test_no_overwrite(tmp_path):
    out=tmp_path/'existing'; out.mkdir(); (out/'keep').write_text('preserve')
    with pytest.raises(FileExistsError): campaign(service(),['01_nominal'],('A',),out)
    assert (out/'keep').read_text()=='preserve'

def test_tamper(tmp_path):
    out=tmp_path/'report'; campaign(service(),['01_nominal'],('A',),out,lambda _:None)
    (out/'01_nominal_A_telemetry.csv').write_text('changed')
    with pytest.raises(ValueError,match='checksum'): verify_bundle(out)

def test_extra_file(tmp_path):
    out=tmp_path/'report'; campaign(service(),['01_nominal'],('A',),out,lambda _:None); (out/'extra').touch()
    with pytest.raises(ValueError,match='inventory'): verify_bundle(out)

def test_failure_no_published_report(tmp_path):
    out=tmp_path/'report'
    with pytest.raises(RuntimeError): campaign(service(FailedDetector()),['01_nominal'],('C',),out,lambda _:None)
    assert not out.exists() and not list(tmp_path.iterdir())

def test_duplicate_scenario(tmp_path):
    with pytest.raises(ValueError): campaign(service(),['01_nominal']*2,('A',),tmp_path/'report')

def test_input_fingerprints():
    h=service().input_hashes('01_nominal'); assert len(h)>5 and all(len(v)==64 for v in h.values())
    assert 'configs/can/trustguard.dbc' in h

def test_terminal_contact_off_grid():
    r=service().run(SimulationRequest('02_freeze',('A',)))['A']; assert r.telemetry[-1]['collision'] and r.telemetry[-1]['tick'] is None
    assert r.telemetry[-1]['time_s']==r.metrics['contact_time_s']

@pytest.mark.parametrize('scenario',SCENARIOS)
def test_virtual_can_j11(scenario):
    s=SimulationService(detector=FixedDetector(.9)); runs=s.run(SimulationRequest(scenario))
    assert s.backend=='python-can VirtualBus' and runs['B'].trajectory==runs['C'].trajectory
    assert all(r.metrics['invalid_frames']==0 for r in runs.values())
