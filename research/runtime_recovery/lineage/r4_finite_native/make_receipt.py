"""Generate QC receipts from explicit independent parent/candidate run workspaces."""
import hashlib,json,re,shutil
from pathlib import Path
import numpy as np
B=Path('candidate');R=B/'receipts'
tags=['control90','control60','r4_90','r4_60','r4_gap','r4_check']
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def gather(t):
 d=Path(t)/'lineage/native_source_graph'
 return {f.name[len(t):]:f for f in d.glob(t+'.*') if f.is_file()}
def fields(log,prefix):
 return {k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',next((l for l in log.splitlines() if l.startswith(prefix)),''))}
def run(t):
 a=gather(t);log=Path(t+'.log').read_text()
 q=json.loads(a['.json'].read_text());g=json.loads((Path(t)/'lineage/single_execution_owner/grade.json').read_text())['runs'][t]
 auth=json.loads(next(l.split(' ',1)[1] for l in log.splitlines() if l.startswith('EXECUTION_AUTHORIZATION ')))
 assert not g['fit_called'] and not g['future_direction'] and g['max_open']<=1
 p={name:{'calls':int(c),'ns':int(ns)} for name,c,ns in re.findall(r'^UPSTREAM_PROFILE (\w+) calls=(\d+) ns=(\d+)',log,re.M)}
 info=fields(log,'FINITE_R4');e=fields(log,'EVENT_POLICY');f=fields(log,'FINITE_678')
 assert e['fallback']==f['rewinds']==0
 if t.startswith('r4'):
  assert info['accepted']==info['expired']+info['resident']
  assert info['delivered']==info['accepted']+info['stale']+info['invalid']+info['duplicates']
  assert info['raw_teaching_rows']==info['historical_undo_rows']==0 and info['impulse_bytes']==72 and info['cells']==2004
  assert info['reads']==p['R4']['calls'] and info['resident']<=info['peak']
  assert info['prior_reads']>0
  assert info['peak_touched']<=info['cells']
 return dict(metrics=q,grade=g,auth=auth,profile=p,finite_r4=info,artifacts={k:sha(v) for k,v in a.items()})
def compare(t,u,cut_ms=None):
 a,b=gather(t),gather(u);files=[k for k in a if not k.endswith(('.json','.npz'))];assert len(files)==23 and set(a)==set(b)
 exact=[k for k in sorted(files) if sha(a[k])==sha(b[k])]
 with np.load(a['.projection.npz']) as x,np.load(b['.projection.npz']) as y:
  assert x.files==y.files;proj={k:bool(np.array_equal(x[k],y[k])) for k in x.files}
 L=np.fromfile(a['.lifecycle'],'i8').reshape(-1,9)
 M=np.fromfile(b['.lifecycle'],'i8').reshape(-1,9)
 r=dict(a=t,b=u,exact=exact,different=sorted(set(files)-set(exact)),projection_equal=proj,lifecycle_exact=bool(np.array_equal(L,M)))
 if cut_ms is not None:
  x,y=L[L[:,4]<cut_ms],M[M[:,4]<cut_ms]
  r['initial_hour']={'cutoff_ms':cut_ms,'parent_events':len(x),'candidate_events':len(y),'exact':bool(np.array_equal(x,y))}
  assert r['initial_hour']['exact']
 return r
runs={t:run(t) for t in tags}
comparisons=[compare('control90','r4_90',runs['control90']['auth']['first']+3600000),compare('control60','r4_60',runs['control60']['auth']['first']+3600000),compare('r4_90','r4_check')]
assert len(comparisons[2]['exact'])==23 and all(comparisons[2]['projection_equal'].values())
assert runs['r4_gap']['finite_r4']['stale']==3 and runs['r4_gap']['metrics']['entries']==0
assert runs['r4_90']['finite_r4']==runs['r4_check']['finite_r4']
qc=json.loads(next(l.split(' ',1)[1] for l in Path('r4_check.log').read_text().splitlines() if l.startswith('NATIVE_LANE_QC ')))
assert qc['source_records']['expired_probe_rejected'] and qc['source_records']['fresh_probe_read'] and qc['source_records']['expired_frame_lane_rejected']
peak=max(runs[t]['finite_r4']['peak'] for t in ('r4_90','r4_60','r4_gap','r4_check'))
old=512*(2*8+6*8+228*4+26*4+2*4);new=peak*72
receipt=dict(status='research_candidate_not_promoted',parent_commit='b145a1104bda7b7bb6430cd15094cd67ad1c14a8',parent_archive_sha256='969dadddf795e4f2645a9e00ac6a05b04e94177d930989720f817901e8b8a9b6',scope='R4 source-owned compact finite adaptive memory; preserve directional geometry and weighting constants; no historical raw rows, undo chain, or fallback',direct_horizon_ms=3600000,distinct_real_quotes=158000,runs=runs,comparisons=comparisons,checked_native_lanes=qc,unit_test=Path('r4_unit.log').read_text(),memory_comparison=dict(parent_raw_reserve_payload_bytes=old,candidate_max_impulse_payload_bytes=new,reduction=1-new/old,parent_cells=2*3*4*243,candidate_cells=2004,notes='R4 teacher payload only; parent reaches 512-row logical reserve, candidate max measured cumulative resident; excludes aggregate state, prior quote scratch and allocator overhead'),performance_notes='Fresh control and candidate run sequentially, same pinned deps, tape and chunk; R4 query timing is not total R4 update cost. No end-to-end acceleration established at this scale.',limits=['R4 finite source-fill expiry changes behavior legitimately beyond first hour; old infinite-tail equivalence not claimed','Old kernel time constants retained only as within-window weights','No general independence of downstream/account state from earlier decisions','Candidate and control both show losses on both active segments; full 71.8M, walk-forward and MT5 validation pending','V11 separate native archive and V17–V21 publication fanout remain; no 30k qps achievement'])
for f in [t+'.log' for t in tags]+['build678.log','buildr4_final.log','r4_unit.log','dependencies.log']:
 shutil.copy2(f,R/('r4finite_'+f))
(R/'r4_finite_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS exact checked artifacts',len(comparisons[2]['exact']),'raw reserve vs compact impulse bytes',old,new)
for t in tags:
 r=runs[t];print(t,r['grade']['end_to_end_qps'],r['metrics']['entries'],r['metrics']['end_balance_cents'])
