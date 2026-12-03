import hashlib,json,io
from zipfile import ZipFile
from pathlib import Path
import pytest
from trustguard.system.service import SimulationService,ROOT
from trustguard.system.dashboard_view import (simulate, sample, display_value, residual, road_figure,
    series_figure, trace_table, compare_table, benchmark_names, benchmark_report, benchmark_table, export_run)
from test_j07_faults import MemoryNetwork
from test_j10_supervisor import FixedDetector

@pytest.fixture(scope='module')
def bundle():
    return simulate('09_low_visibility',('A','B','C'),SimulationService(network_factory=MemoryNetwork,detector=FixedDetector(.9)))

@pytest.mark.parametrize('mode',['A','B','C'])
def test_replay_samples(bundle,mode):
    r=bundle['results'][mode]; assert sample(r,0)['time_s']==0
    end=sample(r,len(r.telemetry)-1); assert end['terminal'] and end['ai_score'] is None and end['applied_brake_pct'] is None
    assert len(road_figure(r).frames)==len(r.telemetry)

@pytest.mark.parametrize('index',[-1,100000,True])
def test_bad_index(bundle,index):
    with pytest.raises(ValueError): sample(bundle['results']['B'],index)

@pytest.mark.parametrize('value',[None,float('nan')])
def test_missing_display(value): assert display_value(value)=='N/D'

def test_residual_missing(): assert residual({'radar_distance_m':0,'camera_distance_m':None}) is None

def test_residual_zero(): assert residual({'radar_distance_m':0,'camera_distance_m':0})==0

def test_residual(): assert residual({'radar_distance_m':3,'camera_distance_m':8})==5

def test_modes(bundle):
    r=bundle['results']; assert list(r)==['A','B','C']; assert r['B'].trajectory==r['C'].trajectory
    assert bundle['threshold']==.5 and bundle['backend'].startswith('test double')

def test_plot_series(bundle):
    r=bundle['results']; fig=series_figure(r,['true_gap_m'],'gap','m'); assert len(fig.data)==3
    assert list(fig.data[0].y)==[x['true_gap_m'] for x in r['A'].telemetry]

def test_trace_filter(bundle):
    r=bundle['results']['C']; d=trace_table(r,'RadarObservation',0); assert len(d) and set(d.message)=={'RadarObservation'} and set(d.Tick)=={0}

def test_trace_all(bundle):
    r=bundle['results']['C']; assert len(trace_table(r))==r.metrics['frames']

def test_compare(bundle):
    d=compare_table(bundle['results']); assert list(d.Mode)==['A','B','C']; assert list(d.Collision)==[True,False,False]

def test_export(bundle):
    with ZipFile(io.BytesIO(export_run(bundle))) as z:
        assert len(z.namelist())==14
        h=json.loads(z.read('checksums.json')); assert set(h)==set(z.namelist())-{'checksums.json'}
        assert all(hashlib.sha256(z.read(n)).hexdigest()==v for n,v in h.items())
        m=json.loads(z.read('summary.json')); assert m['schema']=='J13-replay-v1' and m['threshold']==.5
        assert m['metrics']['A']['collision'] is True

def test_no_model_for_ab():
    b=simulate('01_nominal',('A','B'),SimulationService('absent_test_model',network_factory=MemoryNetwork)); assert b['threshold'] is None

def test_missing_model_c():
    with pytest.raises(FileNotFoundError): simulate('01_nominal',('C',),SimulationService('absent_test_model',network_factory=MemoryNetwork))

def test_empty_catalog(tmp_path): assert benchmark_names(tmp_path)==()

@pytest.mark.parametrize('name',['../J12','not_here'])
def test_invalid_report(tmp_path,name):
    with pytest.raises(ValueError): benchmark_report(name,tmp_path)

@pytest.fixture
def report_folder(tmp_path):
    # Minimal synthetic fixture for verifying the J12 inventory and reader.
    p=tmp_path/'reports/test_results/J12_fixture'; p.mkdir(parents=True)
    modes={m:dict(collisions=0,simulations=1,recall=None) for m in 'ABC'}
    summary=dict(schema=1,simulation_count=3,case_count=1,metrics={k:modes for k in ['all','regression','fresh']})
    (p/'summary.json').write_text(json.dumps(summary)); (p/'runs.csv').write_text('mode\nA\nB\nC\n')
    (p/'paired.csv').write_text('case,introduced\ncase1,False\n'); (p/'episodes.csv').write_text('case,detected\ncase1,True\n')
    (p/'requirements.csv').write_text('requirement,status\nFSR-01,TEST_EVIDENCE_PASSED\n'); (p/'plan.json').write_text('[]')
    (p/'checksums.json').write_text(json.dumps({f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in p.iterdir()}))
    return tmp_path,p

def test_benchmark_report(report_folder):
    root,p=report_folder; assert benchmark_names(root)==('J12_fixture',)
    r=benchmark_report('J12_fixture',root); assert len(r['runs'])==3 and list(benchmark_table(r,'all').Mode)==['A','B','C']

def test_benchmark_tamper(report_folder):
    root,p=report_folder; (p/'runs.csv').write_text('bad')
    with pytest.raises(ValueError,match='checksum'): benchmark_report('J12_fixture',root)

def test_benchmark_invalid_cohort(report_folder):
    root,p=report_folder
    with pytest.raises(ValueError): benchmark_table(benchmark_report('J12_fixture',root),'bad')

def test_j13_virtual_can():
    b=simulate('09_low_visibility',('A','B','C'),SimulationService(detector=FixedDetector(.9)))
    assert b['backend']=='python-can VirtualBus' and list(compare_table(b['results']).Collision)==[True,False,False]
    assert 'payload_hex' in trace_table(b['results']['A']).columns

def test_j13_streamlit_home():
    from streamlit.testing.v1 import AppTest
    at=AppTest.from_file(str(ROOT/'dashboard/app.py'),default_timeout=30).run()
    assert not at.exception and 'ADAS TrustGuard' in at.title[0].value
    at.radio[0].set_value('Benchmark J12').run(); assert not at.exception

def test_j13_streamlit_simulation():
    from streamlit.testing.v1 import AppTest
    at=AppTest.from_file(str(ROOT/'dashboard/app.py'),default_timeout=60).run()
    at.multiselect[0].set_value(['A','B']); at.button[0].click().run()
    assert not at.exception and at.session_state['bundle'] is not None
    for page in ['Simulation & rejeu','Perception & CAN','IA & Safety','Export']:
        at.radio[0].set_value(page).run(); assert not at.exception
