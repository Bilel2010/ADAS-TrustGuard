import csv,json,math
from pathlib import Path
import numpy as np
import pytest
from trustguard.dataset.features import FEATURE_COLUMNS
from trustguard.ai.detector import Detector,matrix,fit_medians,impute,rule_reasons
from trustguard.ai.evaluation import binary,calibrate,evaluate
from trustguard.ai.training import features,load_split,train


def row(v=30):
    r={k:0. for k in FEATURE_COLUMNS};r.update(radar_distance_m=v,camera_distance_m=v,fused_distance_m=v,radar_quality=1.,camera_quality=1.,radar_message_count=1,camera_message_count=1,radar_age_fresh=1,camera_age_fresh=1,radar_status_ok=1,camera_status_ok=1,fusion_normal=1,history_count_5=5);return r

@pytest.fixture(scope='module')
def detector():
    d=Detector.fit([row(20+i*.3) for i in range(80)],n_estimators=20,max_samples=32,seed=42);d.threshold=.55;return d

def test_feature_count(): assert matrix([row()]).shape==(1,39)
def test_order(): assert np.array_equal(matrix([row()]),matrix([dict(reversed(list(row().items())))]))
@pytest.mark.parametrize('extra',['anomaly','true_gap_m','trajectory_id','tick','proposed_brake_pct'])
def test_extra_forbidden(extra):
    with pytest.raises(ValueError): matrix([dict(row(),**{extra:1})])
def test_missing_column():
    r=row();r.pop('radar_quality')
    with pytest.raises(ValueError): matrix([r])
@pytest.mark.parametrize('v',[float('nan'),float('inf'),-float('inf'),True,'bad'])
def test_bad_value(v):
    with pytest.raises(ValueError): matrix([dict(row(),residual_m=v)])
def test_blank_is_missing(): assert np.isnan(matrix([dict(row(),radar_distance_m='')])[0,0])
def test_none_is_missing(): assert np.isnan(matrix([dict(row(),radar_distance_m=None)])[0,0])
def test_median(): assert np.array_equal(fit_medians(np.array([[1,np.nan],[3,np.nan],[np.nan,np.nan]])),[2,0])
def test_imputation(): assert np.array_equal(impute(np.array([[np.nan,5.]]),np.array([2.,3.])),[[2,5]])
def test_fit_medians_nominal_only(detector):
    before=detector.medians.copy();detector.score([row(500),dict(row(),radar_distance_m=None)]);assert np.array_equal(before,detector.medians)
def test_repeatability(detector):
    d=Detector.fit([row(20+i*.3) for i in range(80)],n_estimators=20,max_samples=32,seed=42);assert np.array_equal(d.score([row(23)]),detector.score([row(23)]))
def test_score_direction(detector): assert detector.score([row(500)])[0]>detector.score([row(31)])[0]
def test_prediction_threshold(detector): assert np.array_equal(detector.predict([row(22),row(500)]),detector.score([row(22),row(500)])>=detector.threshold)
def test_uncalibrated():
    d=Detector.fit([row(),row(31)],n_estimators=5,max_samples=2)
    with pytest.raises(ValueError): d.predict([row()])
def test_roundtrip(detector,tmp_path):
    p=tmp_path/'model.joblib';detector.save(p);d=Detector.load(p);assert d.threshold==detector.threshold and np.array_equal(d.score([row(),row(500)]),detector.score([row(),row(500)]))
def test_nominal_rule(): assert not rule_reasons(row())
@pytest.mark.parametrize('change,expected',[(dict(residual_m=6),'residual'),(dict(camera_quality=.2),'quality'),(dict(radar_age_fresh=0),'freshness'),(dict(radar_message_count=2),'message_count'),(dict(radar_distance_m_missing=1),'missing'),(dict(fusion_inconsistent=1),'fusion_inconsistent')])
def test_rules(change,expected): assert expected in rule_reasons(dict(row(),**change))
def test_residual_boundary(): assert 'residual' not in rule_reasons(dict(row(),residual_m=5))
def test_metrics():
    m=binary([0,0,1,1],[0,1,0,1]);assert [m[k] for k in ('tn','fp','fn','tp')]==[1,1,1,1] and m['f1']==.5 and m['fpr']==.5
@pytest.mark.parametrize('cap',[0,.25,.5,1])
def test_calibration_cap(cap):
    s=[.1,.2,.3,.4,.2,.5,.6];y=[0,0,0,0,1,1,1];t,m=calibrate(s,y,cap);assert m['fpr']<=cap and m==binary(y,np.array(s)>=t)
def test_calibration_ties():
    t,m=calibrate([.5,.5,.6],[0,1,1],0);assert t==.6 and m['recall']==.5
def test_calibration_all_equal():
    t,m=calibrate([.5,.5],[0,1],0);assert t>.5 and m['fpr']==0 and m['recall']==0

def labels():
    return [dict(trajectory_id='t',tick=i,group_id='g',planned_kind='freeze',anomaly=a,evaluation_eligible=e) for i,(a,e) in enumerate([(0,1),(1,1),(1,1),(0,0),(1,1),(0,0)])]
def test_post_event_excluded():
    m=evaluate(labels(),[0,0,1,1,0,1]);assert m['fp']==0 and m['excluded_post_event']==2 and m['fn']==2

def test_episode_metrics():
    m=evaluate(labels(),[0,0,1,1,0,1]);assert m['episodes']==2 and m['episodes_detected']==1 and m['delay_median_ms']==100 and m['detected_groups']==1

def test_no_hit_delay(): assert evaluate(labels(),[0]*6)['delay_median_ms'] is None

def test_metadata_removed(): assert features([dict(row(),trajectory_id='a',tick=0)])==[row()]
def test_reject_transport(tmp_path):
    with pytest.raises(ValueError,match='VirtualBus'): train(tmp_path,'j08','j09',{},dict(transport='test double'))
def test_preview_protected(tmp_path):
    with pytest.raises(ValueError,match='distinct'): train(tmp_path,'j08','j09',{},dict(transport='test double'),allow_test_double=True)
def test_no_overwrite(tmp_path):
    (tmp_path/'models/j09').mkdir(parents=True)
    with pytest.raises(FileExistsError): train(tmp_path,'j08','j09',{},dict(transport='python-can VirtualBus'))
