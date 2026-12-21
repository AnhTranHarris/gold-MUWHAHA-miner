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
 if j['native_score_graph']:
  g=j['native_score_graph'];assert not g['errors'] and g['stats']['failures']==0
  if g['diagnostic']:
   assert len(g['reference_fields'])==len(g['discrete_checks'])==7
   assert min(g['reference_fields'].values())>0 and min(g['discrete_checks'].values())>0
   assert max(g['max_abs'].values())<=8e-6
  else:assert g['normal_python_inference_boundaries']==0
  assert g['stats']['shared_authority_reads']==2*g['stats']['V5']
 return j
tags=['control90','score90','scorecheck90','control60','score60','controlgap','scoregap','scoregapfast','scorerepeat90']
runs={t:run(t) for t in tags}
pairs=[('control90','score90'),('control90','scorecheck90'),('control60','score60'),('controlgap','scoregap'),('controlgap','scoregapfast'),('control90','scorerepeat90')]
comparisons={a+'__'+c:compare(a,c) for a,c in pairs}
keys=['V5','V5local','transition','V6','V7','V8','V10']
def time(a,c):
 x,y=runs[a],runs[c];xs=x['stages'];ys=y['stages']
 stage={k:{'control_s':xs[k]['ns']/1e9,'candidate_s':ys[k]['ns']/1e9,'reduction_pct':100*(1-ys[k]['ns']/xs[k]['ns'])} for k in keys}
 b=sum(v['control_s'] for v in stage.values());d=sum(v['candidate_s'] for v in stage.values())
 q0=x['grade']['end_to_end_qps'];q1=y['grade']['end_to_end_qps']
 return dict(control_qps=q0,candidate_qps=q1,improvement_pct=100*(q1/q0-1),control_targeted_total_s=b,candidate_targeted_total_s=d,targeted_reduction_pct=100*(1-d/b),stages=stage)
timing={a+'__'+c:time(a,c) for a,c in pairs if c not in ('scorecheck90','scoregap')}
assert sha(w/'rebuild_owner.so')==sha(b/'lineage/native_score_graph/owner.so')
stat=dict(parent_commit='06b69cd58fb2e913d0b039a5d4cf6378e9646f12',parent_archive_sha256='0fe8c7f12dccbdda91b9fc901036165b09b7ae1430af9e9d0779e41786147da5',
 status='research_candidate_absolute_throughput_gate_not_met',distinct_real_quotes=158000,reference_runs=['scorecheck90','scoregap'],runs=runs,comparisons=comparisons,
 comparison_summary={k:{'exact':sum(x['exact'] for x in v.values()),'total':len(v)} for k,v in comparisons.items()},timing=timing,
 independent_rebuild={'binary_sha256':sha(w/'rebuild_owner.so'),'byte_identical':True,'protected_runtime_modified':False},
 confirmed_contract={'native_boundaries':['V5','V5_local','V5_transition','V6','V7','V8','V10'],'native_frozen_bank':'readonly contiguous buffers held for one isolated process; no C++ coefficient copy','model_config_bytes':runs['score90']['native_score_graph']['immutable_bytes'],'no_added_historical_archive':True,'raw_ledger_horizon_unchanged':True,'training_fit':False,'common_score_cache':'full 30-field source context key; one current event; 2 proven reuse hits per V5 callback','native_math':'shared resident tree and pinned NumPy native BLAS ABI','adaptive_books':'production uses original native finite V5 handles; diagnostic independent reference handles','reference_numeric_tolerance':'8e-6 absolute + 8e-6 relative; discrete checks exact; full artifacts byte identical'},
 limitations=['Only seven listed normal inference callbacks are replaced; startup and remaining policy/teacher/route callbacks still use Python.','Timing measured inside the connected source replay (not installation/startup); stage times depend on host and are not all pure inference.','No generalization, threshold changes, quote pruning or new fit. Numerical equivalence is measured, not proven for all input values.','Existing V17/V15 specialist counterfactual beyond 120 seconds, V18/V19–V21 infinite adaptive decay, offline research audit outputs and incomplete frozen model family coverage are inherited.','Actual reference economics in this QC slice are negative; this is not a profitability breakthrough.','Full 71,794,750-quote population, unseen walk-forward survivability and MT5/live deployment unproven; absolute 30,000 QPS gate not met.'])
(b/'receipts/native_score_graph_receipt.json').write_text(json.dumps(stat,indent=2)+'\n')
print(json.dumps({'comparisons':stat['comparison_summary'],'timing':timing,'reference':{t:{'fields':sum(runs[t]['native_score_graph']['reference_fields'].values()),'discrete':sum(runs[t]['native_score_graph']['discrete_checks'].values()),'max_abs':max(runs[t]['native_score_graph']['max_abs'].values())} for t in stat['reference_runs']},'economics':{t:{k:runs[t][k] for k in ('settled_cash_cents','win_trades','loss_trades','flat_trades')} for t in ('score90','score60','scoregapfast')}},indent=2))
