"""Versioned, checksum-verified report bundle. No deserialization of executable objects."""
import csv
import json
import platform
import shutil
import tempfile
from pathlib import Path
from importlib.metadata import version, PackageNotFoundError
from .service import SimulationRequest, checked_name, sha256

SCHEMA=1

def write_csv(path, rows):
    if not rows: raise ValueError('empty rows')
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=keys); w.writeheader(); w.writerows(rows)


def dump(path, data):
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def versions():
    out={'python':platform.python_version()}
    for name in ('python-can','cantools','scikit-learn','numpy'):
        try: out[name]=version(name)
        except PackageNotFoundError: out[name]=None
    return out


def campaign(service, scenarios, modes, output, progress=print):
    """Publish only after all simulations and export checks succeed."""
    scenarios=tuple(scenarios); modes=tuple(modes)
    if not scenarios or len(scenarios)!=len(set(scenarios)): raise ValueError('select unique scenarios')
    requests=[SimulationRequest(s,modes) for s in scenarios]
    if any(s not in service.catalog() for s in scenarios): raise ValueError('unknown scenario')
    output=Path(output); output.parent.mkdir(parents=True,exist_ok=True)
    if output.exists(): raise FileExistsError(output)
    stage=Path(tempfile.mkdtemp(prefix='.j11-',dir=output.parent))
    try:
        summary=dict(schema=SCHEMA,backend=service.backend,versions=versions(),model_sha256=None,scenarios={},input_sha256={})
        for req in requests:
            progress(f'[RUN] {req.scenario} | modes={",".join(modes)}')
            before=service.input_hashes(req.scenario)
            results=service.run(req)
            if service.input_hashes(req.scenario)!=before: raise RuntimeError('inputs changed')
            for k,h in before.items():
                if k in summary['input_sha256'] and summary['input_sha256'][k]!=h: raise RuntimeError('inputs changed during campaign')
                summary['input_sha256'][k]=h
            summary['scenarios'][req.scenario]={}
            for mode,result in results.items():
                prefix=f'{req.scenario}_{mode}'
                for name,rows in [('trajectory',result.trajectory),('decisions',result.decisions),('can_trace',result.can_trace),('telemetry',result.telemetry)]:
                    write_csv(stage/f'{prefix}_{name}.csv',rows)
                summary['scenarios'][req.scenario][mode]=result.metrics
                progress(f'[RESULT] {mode}: collision={result.metrics["collision"]} | cycles={result.metrics["cycles"]} | min_gap={result.metrics["min_gap_m"]:.3f} m')
        summary['model_sha256']=service.model_sha256 if 'C' in modes else None
        summary['totals']={m:dict(simulations=len(scenarios),collisions=sum(s[m]['collision'] for s in summary['scenarios'].values()),ai_alert_cycles=sum(s[m]['ai_alert_cycles'] for s in summary['scenarios'].values())) for m in modes}
        dump(stage/'summary.json',summary)
        dump(stage/'checksums.json',{p.name:sha256(p) for p in sorted(stage.iterdir())})
        verify_bundle(stage)
        if output.exists(): raise FileExistsError(output)
        stage.rename(output)
    except BaseException:
        shutil.rmtree(stage,ignore_errors=True); raise
    progress(f'[PASS] {len(requests)*len(modes)} simulations | {output}')
    return summary


def verify_bundle(folder):
    """Check inventory, hashes and schema. Integrity, not authenticity or safety proof."""
    folder=Path(folder)
    checks=json.loads((folder/'checksums.json').read_text(encoding='utf-8'))
    if not isinstance(checks,dict) or 'summary.json' not in checks or 'checksums.json' in checks: raise ValueError('invalid manifest')
    if any(Path(n).name!=n or '/' in n or '\\' in n or n in ('.','..') for n in checks): raise ValueError('unsafe manifest path')
    if {p.name for p in folder.iterdir()}!=set(checks)|{'checksums.json'}: raise ValueError('bundle inventory mismatch')
    for n,h in checks.items():
        p=folder/n
        if not p.is_file() or p.is_symlink() or sha256(p)!=h: raise ValueError(f'checksum mismatch: {n}')
    summary=json.loads((folder/'summary.json').read_text(encoding='utf-8'))
    if summary['schema']!=SCHEMA or not summary['scenarios']: raise ValueError('unsupported schema')
    expected={'summary.json'}
    for s,modes in summary['scenarios'].items():
        checked_name(s); SimulationRequest(s,tuple(modes))
        for m in modes:
            expected.update(f'{s}_{m}_{k}.csv' for k in ('trajectory','decisions','can_trace','telemetry'))
    if set(checks)!=expected: raise ValueError('report schema inventory mismatch')
    return summary
