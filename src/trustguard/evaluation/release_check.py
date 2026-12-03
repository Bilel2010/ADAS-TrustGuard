"""Release readiness for the academic prototype; never a vehicle approval."""
import json
from pathlib import Path
from .safety_case import verify, digest, junit_stats
from .benchmark import verify as verify_benchmark

ROOT = Path(__file__).resolve().parents[3]

def require(condition, message):
    if not condition:
        raise ValueError(message)

def check_counts(stats, expected):
    require(stats['total']==stats['passed']==expected and not any(stats[k] for k in ('failures','errors','skipped')), f'Expected {expected} passing tests, no skips')

def check_safety(summary):
    require(summary['status']=='EVIDENCE_COMPLETE_FOR_REVIEW', 'J14 evidence incomplete')
    require(summary['safety_conclusion']=='NOT_DEMONSTRATED_FOR_REAL_VEHICLE', 'Invalid safety conclusion')
    require(summary['backend']=='python-can VirtualBus', 'VirtualBus evidence required')
    require(summary['requirements']==summary['selected_test_evidence_passed']==13, 'Requirement evidence incomplete')
    require(summary['simulation_count']==141, 'Benchmark incomplete')
    require(len(summary['open_risks'])==8 and all(r['status']=='OPEN' for r in summary['open_risks']), 'Residual risk register must remain open')
    check_counts(summary['latest_tests'],537)

def check_browser(reviewed):
    require(reviewed is True, 'Complete browser acceptance manually before using --browser-reviewed')

def build(root, benchmark, safety, junit, browser_reviewed=False):
    root=Path(root); benchmark=Path(benchmark); safety=Path(safety); junit=Path(junit)
    check_browser(browser_reviewed)
    b=verify_benchmark(benchmark); s=verify(safety); check_safety(s)
    inputs=s['inputs']
    require(digest(benchmark/'checksums.json')==inputs['benchmark_checksums_sha256'], 'J12 report does not match J14')
    for filename,key in [('J12_pytest.xml','j12_junit_sha256'),('J14_pytest.xml','latest_junit_sha256')]:
        require(digest(root/'reports/test_results'/filename)==inputs[key],filename+' differs from J14 evidence')
    for name,h in b['source_sha256'].items():
        p=(root/name).resolve()
        require(p.is_relative_to(root.resolve()) and p.is_file() and digest(p)==h,'J12 source changed: '+name)
    stats=junit_stats(junit); check_counts(stats,547)
    require(stats['j13_passed']==stats['j13_total']==28, 'Dashboard tests incomplete')
    require((root/'models/j09/isolation_forest.joblib').is_file(), 'Missing locally trained model')
    require((root/'models/j09/model_card.json').is_file(), 'Missing model card')
    card=json.loads((root/'models/j09/model_card.json').read_text(encoding='utf-8-sig'))
    require(digest(root/'models/j09/isolation_forest.joblib')==b['model_sha256'], 'Model differs from J12 benchmark')
    dataset_checks=root/'reports/test_results/J08/checksums.json'
    require(digest(dataset_checks)==b['dataset_checksums_sha256']==card['dataset_checksums_sha256'], 'Dataset provenance mismatch')
    return dict(status='ACADEMIC_RELEASE_READY_FOR_REVIEW', safety_conclusion=s['safety_conclusion'], tests=stats, simulation_count=s['simulation_count'], selected_evidence=s['selected_test_evidence_passed'], open_risks=len(s['open_risks']), collision_counts={m:b['metrics']['all'][m]['collisions'] for m in 'ABC'}, browser_acceptance='USER_DECLARED_REVIEWED', hashes={'j15_junit':digest(junit),'j14_checksums':digest(safety/'checksums.json'),'j12_checksums':digest(benchmark/'checksums.json'),'model':digest(root/'models/j09/isolation_forest.joblib'),'model_card':digest(root/'models/j09/model_card.json')})
