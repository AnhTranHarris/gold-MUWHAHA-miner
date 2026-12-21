"""Validate matched real-quote outputs, full packets, timing and native rebuild."""
import hashlib,json,re,sys
from pathlib import Path
import numpy as np
w=Path(sys.argv[1]).resolve()
b=Path(sys.argv[2]).resolve()
def pipeline(tag):return w/tag/'lineage/native_source_graph'
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def packet(s,key):return json.loads(re.search(r'^'+key+r' (\{[^\n]+\})',s,re.M).group(1))
def compare(a,c):
 p,q=pipeline(a),pipeline(c);checks={}
 for f in sorted(p.glob(a+'.*')):
  if f.suffix=='.json':continue
  g=q/f.name.replace(a+'.',c+'.')
  if f.suffix=='.npz':
   with np.load(f) as x,np.load(g) as y:
    assert x.files==y.files
    for k in x.files:
     ax=x[k];ay=y[k];assert ax.dtype==ay.dtype and ax.shape==ay.shape
     hx=hashlib.sha256(ax.tobytes()).hexdigest();hy=hashlib.sha256(ay.tobytes()).hexdigest()
     checks[f.name.removeprefix(a+'.')+':'+k]={'control_sha256':hx,'candidate_sha256':hy,'exact':hx==hy}
  else:
   hx=sha(f);hy=sha(g);checks[f.name.removeprefix(a+'.')]={'control_sha256':hx,'candidate_sha256':hy,'exact':hx==hy}
 assert len(checks)==25 and all(x['exact'] for x in checks.values()),(a,c,checks)
 return checks
def run(t):
 p=pipeline(t);s=(w/(t+'.log')).read_text();m=json.loads((p/(t+'.json')).read_text())
 grade=json.loads((w/t/'lineage/single_execution_owner/grade.json').read_text())['runs'][t]
 source=json.loads((p/(t+'.source.json')).read_text())
 life=np.fromfile(p/(t+'.lifecycle'),'<i8').reshape(-1,9)
 y=life[life[:,-1]==2,7]
 assert len(y)==m['settled'] and not grade['fit_called'] and not grade['future_direction'] and 0<=grade['max_open']<=1
 j=dict(metrics=m,grade=grade,source_contract={k:source[k] for k in ('coverage','fit_called','retrospective_direction','external_offer_rows_supplied','original_fallback_used')},
        settled_cash_cents=int(y.sum()),win_trades=int((y>0).sum()),loss_trades=int((y<0).sum()),flat_trades=int((y==0).sum()),authorization=packet(s,'EXECUTION_AUTHORIZATION'),log_sha256=sha(w/(t+'.log')))
 j['stages']={k:{'calls':int(n),'ns':int(v)} for k,n,v in re.findall(r'UPSTREAM_PROFILE (\w+) calls=(\d+) ns=(\d+)',s)}
 j['resident']=packet(s,'RESIDENT')
 j['native_score_graph']=packet(s,'NATIVE_SCORE_GRAPH') if 'NATIVE_SCORE_GRAPH {' in s else None
 j['native_late_source']=packet(s,'NATIVE_LATE_SOURCE') if 'NATIVE_LATE_SOURCE {' in s else None
 j['v18_finite_memory']=packet(s,'V18_FINITE_MEMORY') if 'V18_FINITE_MEMORY {' in s else None
 j['upstream']=packet(s,'UPSTREAM_REDESIGN')
 if j['native_late_source']:
  g=j['native_late_source'];assert not g['errors'] and g['stats']['failures']==0
  if g['diagnostic']:
   assert len(g['reference'])==7 and all(v['calls'] and v['fields'] for v in g['reference'].values())
   assert max(v['max_abs'] for v in g['reference'].values())<=8e-6
  else:
   assert g['v16']['publication']['materialized_queries']==0
   assert g['v16']['anchors']==g['v16']['active']==g['v16']['deltas']==0
 if j['v18_finite_memory']:
  assert all(v['accepted']==v['live']+v['expired'] for v in j['v18_finite_memory'].values())
 if j['native_score_graph']:
  g=j['native_score_graph'];assert not g['errors'] and g['stats']['failures']==0
  if g['diagnostic']:
   assert len(g['reference_fields'])==len(g['discrete_checks'])==7
   assert min(g['reference_fields'].values())>0 and min(g['discrete_checks'].values())>0
   assert max(g['max_abs'].values())<=8e-6
  else:assert g['normal_python_inference_boundaries']==0
  assert g['stats']['shared_authority_reads']==2*g['stats']['V5']
 return j
tags=['control90','late90','latecheck90','control60','late60','controlgap','lategap','lategapfast','latefinal90','finite90','finite60','finitegap','finiterepeat90','default90']
runs={t:run(t) for t in tags}
pairs=[('control90','late90'),('control90','latecheck90'),('control60','late60'),('controlgap','lategap'),('controlgap','lategapfast'),('control90','latefinal90'),('control90','finite90'),('control60','finite60'),('controlgap','finitegap'),('finite90','finiterepeat90'),('control90','default90')]
comparisons={a+'__'+c:compare(a,c) for a,c in pairs}
def book_check(a,c):
 ref=runs[a]['upstream']['finite_adaptation'];now=runs[c]['native_late_source']['finite_books']
 keys=['resident','peak_sum','expired','stale_on_arrival','accepted','capacity_bytes']
 assert now['r62'][:6]==[ref['r62'][k] for k in keys]
 assert [now['v13'][i] for i in (3,4,5,6,7,8)]==[ref['v13'][k] for k in keys]
 assert now['v13'][12]==ref['v13_teacher_identity_consumed']
 return True
book_checks={a+'__'+c:book_check(a,c) for a,c in pairs if a.startswith('control')}
keys=['V12','V13','V16','V17','V18','V19','V20','V21']
def timing(a,c):
 x,y=runs[a],runs[c];xs=x['stages'];ys=y['stages']
 stage={k:{'control_s':xs[k]['ns']/1e9,'candidate_s':ys[k]['ns']/1e9,'reduction_pct':100*(1-ys[k]['ns']/xs[k]['ns'])} for k in keys}
 t0=sum(stage[k]['control_s'] for k in keys[:3]);t1=sum(stage[k]['candidate_s'] for k in keys[:3])
 q0=x['grade']['end_to_end_qps'];q1=y['grade']['end_to_end_qps']
 return dict(control_qps=q0,candidate_qps=q1,improvement_pct=100*(q1/q0-1),native_late_control_s=t0,native_late_candidate_s=t1,reduction_pct=100*(1-t1/t0),stages=stage)
bench={a+'__'+c:timing(a,c) for a,c in pairs if c not in ('latecheck90','lategap') and a.startswith('control')}
rebuilt={}
for q,p in [('owner','native_late_source/owner.so'),('graph','native_source_graph/source_graph.so')]:
 hx=sha(w/('rebuild_late_'+q+'.so'));hy=sha(b/'lineage'/p);assert hx==hy;rebuilt[q]=hx
syn=json.loads((w/'v18_unit.log').read_text());assert syn['max_abs']<=2e-6 and syn['gap_max_abs']<=2e-6 and syn['strict_boundary_zero']
old=10*49152*120+49152*80
footprint={t:sum(v['peak']*v['impulse_bytes']+v['peak_cells']*v['cell_bytes'] for v in runs[t]['v18_finite_memory'].values()) for t in ('finite90','finite60','finitegap','finiterepeat90','default90')}
stat=dict(parent_commit='2b8877fbedae85f9061f323cc7f37eb386cdec67',parent_archive_sha256='41852abe43551958dc427ace3fa46cbcc4761d3086565d011116758e7aff62da',
 status='research_candidate_absolute_throughput_gate_not_met',distinct_real_quotes=158000,reference_runs=['latecheck90','lategap'],runs=runs,comparisons=comparisons,
 comparison_summary={k:{'exact':sum(x['exact'] for x in v.values()),'total':len(v)} for k,v in comparisons.items()},timing=bench,finite_book_equivalence=book_checks,
 independent_rebuild={'binary_sha256':rebuilt,'byte_identical':True,'protected_runtime_modified':False},
 v18_finite={'default_research_owner':True,'synthetic_qc':syn,'legacy_dense_payload_bytes':old,'finite_peak_payload_upper_bound_bytes':footprint,'excludes':'container overhead, pending suffix, model banks, runtime RSS','strict_source_fill_horizon_ms':3600000,'independent_variants_per_mode':5,'independent_probe':True,'original_clocks_within_horizon':True,'intentional_behavior_change':'received evidence whose original fill age is >=1 hour has zero weight; no silent fallback'},
 confirmed_contract={'native_boundaries':['V12 policy and teacher','V13 static, policy and teacher','V16 policy and early/final teacher'],'frozen_parameter_bytes':325184,'v12_current_native_view':True,'v12_v13_duplicate_python_records':0,'v16_incremental_counterfactual':True,'v16_sparse_delta_bytes':12,'v16_inherited_125s_final_authorization':True,'v16_lazy_queries':'preserve all current addresses; no unused Query materialization; independent provider not qualified','raw_ledger_horizon_unchanged':True,'runtime_fit':False,'specialist_banks':'independent authorities unchanged'},
 limitations=['V18 finite evidence is a deliberate behavioral redesign, not an assertion of identical internal evidence after one hour. Actual execution artifacts are byte identical in the tested slices only.','V16 and V17 retain the inherited 125s counterfactual authorization and V16 still has an outer native received source packet archive. V17 final still traverses bounded branch rows. V19–V21 inherited IIR/discounted state and V9 historical prefix/cache remain to redesign; no claim all memory is finite.','The V16 independent learned provider/sink is not authorized in this frozen research profile; it fails closed instead of using unverified historical records.','Only complete model family 9 is eligible in these replays; no pre-authorization inference.','Economic results remain negative in active slices; no profitability or generalization claim. Full 71,794,750-quote population, 30k QPS and MT5/live deployment remain pending. Timing excludes setup; actual performance subject to host/slice variation.'])
(b/'receipts/native_late_source_receipt.json').write_text(json.dumps(stat,indent=2)+'\n')
print(json.dumps({'comparison_summary':stat['comparison_summary'],'timing':{k:{j:v[j] for j in ('control_qps','candidate_qps','improvement_pct','reduction_pct')} for k,v in bench.items()},'v18_payload':footprint,'finite_books_exact':book_checks,'economics':{t:{k:runs[t][k] for k in ('settled_cash_cents','win_trades','loss_trades','flat_trades')} for t in ('default90','finite60','finitegap')}},indent=2))
