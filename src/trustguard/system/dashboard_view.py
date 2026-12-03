"""Read-only presentation adapters for J11/J12. No actuation or model training."""
import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import pandas as pd
import plotly.graph_objects as go
from .service import ROOT, SimulationRequest, SimulationService, checked_name
from trustguard.evaluation.benchmark import verify

MODES = ('A', 'B', 'C')
COLORS = dict(A='#94a3b8', B='#38bdf8', C='#2dd4bf')

def simulate(scenario, modes, service=None):
    service = service if service is not None else SimulationService()
    request = SimulationRequest(scenario, tuple(modes))
    results = service.run(request)
    # The exact threshold is read from the loaded trusted local model, not guessed.
    threshold = service._model().threshold if 'C' in results else None
    return dict(results=results, backend=service.backend, model_sha256=service.model_sha256,
                threshold=threshold, inputs=service.input_hashes(scenario))

def frame(result):
    return pd.DataFrame(result.telemetry)

def sample(result, index):
    if type(index) is not int or not 0 <= index < len(result.telemetry):
        raise ValueError('invalid replay index')
    return result.telemetry[index]

def display_value(value, unit='', digits=2):
    if value is None or pd.isna(value): return 'N/D'
    if isinstance(value, (int, float)): return f'{value:.{digits}f}{unit}'
    return str(value)

def residual(row):
    a,b = row['radar_distance_m'], row['camera_distance_m']
    return None if a is None or b is None or pd.isna(a) or pd.isna(b) else abs(a-b)

def trace_table(result, message='Tous', tick=None):
    data=pd.DataFrame(result.can_trace)
    if data.empty: return data
    if message!='Tous': data=data[data['message']==message]
    # Tick is the encoded source timestamp, NOT the receiver's arrival tick.
    if tick is not None: data=data[data['Tick']==tick]
    return data.reset_index(drop=True)

def compare_table(results):
    return pd.DataFrame([dict(Mode=m,Collision=r.metrics['collision'],Distance_min_m=r.metrics['min_gap_m'],
        Impact_kmh=r.metrics['impact_ego_speed_kmh'],Cycles=r.metrics['cycles'],Trames=r.metrics['frames'],
        Alertes_IA=r.metrics['ai_alert_cycles']) for m,r in results.items()])

def road_figure(result, index=0):
    """Schematic bumper gap, animated replay of real stored physical samples."""
    rows=result.telemetry; sample(result,index)
    def objects(r):
        gap=max(0.,float(r['true_gap_m']))
        def car(left,right,color,label):
            return go.Scatter(x=[left,right,right,left,left],y=[-.22,-.22,.22,.22,-.22],mode='lines',
                fill='toself',fillcolor=color,line=dict(color='#e2e8f0',width=1),name=label,
                hovertemplate=label+'<extra></extra>',showlegend=False)
        brake=r['applied_brake_pct']
        return [car(-4.4,0,'#dc2626' if brake and brake>0 else '#38bdf8','EGO'),
                car(gap,gap+4.4,'#94a3b8','CIBLE'),
                go.Scatter(x=[-2.2,gap+2.2],y=[.32,.32],mode='text',text=['EGO','CIBLE'],showlegend=False),
                go.Scatter(x=[0,gap],y=[0,0],mode='lines',line=dict(color='#fbbf24',dash='dash',width=3),showlegend=False),
                go.Scatter(x=[gap/2],y=[-.44],mode='text',text=[f'{gap:.2f} m · {r["time_s"]:.2f} s'+(' · CONTACT' if r['collision'] else '')],showlegend=False)]
    frames=[go.Frame(name=str(i),data=objects(r),traces=list(range(5))) for i,r in enumerate(rows)]
    fig=go.Figure(data=objects(rows[index]),frames=frames)
    fig.update_layout(template='plotly_dark',height=275,margin=dict(l=20,r=20,t=45,b=30),
        xaxis=dict(range=[-7,max(float(r['true_gap_m']) for r in rows)+7],title='Distance relative à l’avant ego (m)',fixedrange=True),
        yaxis=dict(range=[-.7,.7],visible=False,fixedrange=True),shapes=[dict(type='line',xref='paper',x0=0,x1=1,y0=y,y1=y,line=dict(color='#64748b',width=1,dash='dash'),layer='below') for y in (-.58,.58)],plot_bgcolor='#25374a',paper_bgcolor='#101c2c',
        updatemenus=[dict(type='buttons',direction='left',x=0,y=1.19,buttons=[
          dict(label='▶ Rejouer',method='animate',args=[None,dict(frame=dict(duration=100,redraw=True),transition=dict(duration=0),fromcurrent=False)]),
          dict(label='Pause',method='animate',args=[[None],dict(mode='immediate',frame=dict(duration=0,redraw=False),transition=dict(duration=0))])])])
    return fig

def series_figure(results, columns, title, ylabel):
    fig=go.Figure()
    for mode,r in results.items():
        data=frame(r)
        for i,col in enumerate(columns):
            fig.add_trace(go.Scatter(x=data['time_s'],y=data[col],name=f'{mode} · {col}',mode='lines',connectgaps=False,
                line=dict(color=COLORS[mode] if len(columns)==1 else ['#38bdf8','#2dd4bf','#fbbf24','#a78bfa'][i%4],dash=['solid','dash','dot'][i%3])))
    fig.update_layout(template='plotly_dark',title=title,xaxis_title='Temps simulé (s)',yaxis_title=ylabel,height=330,
        margin=dict(l=20,r=20,t=50,b=30),legend=dict(orientation='h',y=-.25))
    return fig

def benchmark_names(root=ROOT):
    base=Path(root)/'reports/test_results'
    if not base.is_dir(): return ()
    return tuple(sorted(p.name for p in base.iterdir() if p.is_dir() and not p.is_symlink() and p.name.startswith('J12') and (p/'paired.csv').is_file() and (p/'checksums.json').is_file()))

def benchmark_report(name, root=ROOT):
    checked_name(name)
    if name not in benchmark_names(root): raise ValueError('rapport J12 inconnu ou incomplet')
    folder=Path(root)/'reports/test_results'/name
    summary=verify(folder)
    data={k:pd.read_csv(folder/f'{k}.csv') for k in ('runs','paired','episodes','requirements')}
    if len(data['runs'])!=summary['simulation_count'] or len(data['paired'])!=summary['case_count']:
        raise ValueError('inconsistent benchmark counts')
    return dict(summary=summary,**data)

def benchmark_table(report, cohort):
    if cohort not in ('regression','fresh','all'): raise ValueError('invalid cohort')
    return pd.DataFrame([dict(Mode=m,**report['summary']['metrics'][cohort][m]) for m in MODES])

def csv_bytes(rows):
    rows=list(rows)
    if not rows: raise ValueError('empty export')
    out=io.StringIO(newline=''); fields=list(dict.fromkeys(k for r in rows for k in r))
    w=csv.DictWriter(out,fieldnames=fields); w.writeheader(); w.writerows(rows)
    return out.getvalue().encode('utf-8')

def export_run(bundle):
    """J13 download bundle, distinct from the J11/J12 report schemas."""
    results=bundle['results']; files={}
    meta=dict(schema='J13-replay-v1',backend=bundle['backend'],model_sha256=bundle['model_sha256'],
              threshold=bundle['threshold'],inputs=bundle['inputs'],scenario=next(iter(results.values())).scenario,
              metrics={m:r.metrics for m,r in results.items()})
    files['summary.json']=json.dumps(meta,indent=2,allow_nan=False).encode()
    for mode,r in results.items():
        for name,rows in [('telemetry',r.telemetry),('decisions',r.decisions),('trajectory',r.trajectory),('can_trace',r.can_trace)]:
            files[f'{mode}_{name}.csv']=csv_bytes(rows)
    files['checksums.json']=json.dumps({n:hashlib.sha256(b).hexdigest() for n,b in files.items()},indent=2).encode()
    out=io.BytesIO()
    with ZipFile(out,'w',ZIP_DEFLATED) as z:
        for n,b in files.items(): z.writestr(n,b)
    return out.getvalue()
