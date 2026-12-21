"""Compares actual connected replay outputs and captures measured performance."""
from pathlib import Path
import hashlib,json,re,sys
import numpy as np
w=Path(sys.argv[1]).resolve();b=Path(sys.argv[2]).resolve()
def pipeline(tag):return w/tag/'lineage/native_source_graph'
def compare(a,c):
 p,q=pipeline(a),pipeline(c);checks={}
 for f in sorted(p.glob(a+'.*')):
  if f.suffix=='.json':continue
  g=q/f.name.replace(a+'.',c+'.')
  if f.suffix=='.npz':
   with np.load(f) as x,np.load(g) as y:
    assert x.files==y.files
    for k in x.files:checks[f.name.removeprefix(a+'.')+':'+k]=x[k].tobytes()==y[k].tobytes()
  else:checks[f.name.removeprefix(a+'.')]=f.read_bytes()==g.read_bytes()
 assert len(checks)==25,(a,c,checks)
 return checks
def run(tag):
 s=(w/(tag+'.log')).read_text();m=json.loads((pipeline(tag)/(tag+'.json')).read_text());src=json.loads((pipeline(tag)/(tag+'.source.json')).read_text())
 j=dict(metrics=m,grade_qps=float(re.search(r'"end_to_end_qps": ([\d.]+)',s).group(1)),authorization=json.loads(re.search(r'EXECUTION_AUTHORIZATION (\{[^\n]+\})',s).group(1)),source_contract={k:src[k] for k in ('coverage','fit_called','retrospective_direction','external_offer_rows_supplied','original_fallback_used')})
 j['stages']={k:{'calls':int(n),'ns':int(t)} for k,n,t in re.findall(r'UPSTREAM_PROFILE (\w+) calls=(\d+) ns=(\d+)',s)}
 j['native_v1415']={k:{a:int(v) for a,v in re.findall(r'(\w+)=(\d+)',z)} for k,z in re.findall(r'(NATIVE_V1[45]) ([^\n]+)',s)}
 j['r5']=json.loads(re.search(r'SHARED_CALLBACKS (\{[^\n]+\})',s).group(1))
 j['resident']=json.loads(re.search(r'RESIDENT (\{[^\n]+\})',s).group(1))
 j['source_heads']=json.loads(re.search(r'UPSTREAM_REDESIGN (\{[^\n]+\})',s).group(1))['source_heads']
 if 'R46_COMPACT_RECEIPT ' in s:j['analog']=json.loads(re.search(r'R46_COMPACT_RECEIPT (\{[^\n]+\})',s).group(1))
 if 'NATIVE_LANE_QC ' in s:j['lane_qc']=json.loads(re.search(r'NATIVE_LANE_QC (\{[^\n]+\})',s).group(1))
 j['log_sha256']=hashlib.sha256(s.encode()).hexdigest()
 return j
tags=sys.argv[3:];runs={t:run(t) for t in tags}
pairs=[('fused90','r4790'),('fused60','r4760'),('fusedgap','r47gap'),('fused8k','fullcheck8'),('r4790','r47check'),('repeatfused','r4790'),('r47control','r47repeat'),('r4790','r47repeat'),('fused90','owner90')]
comparisons={a+'__'+c:compare(a,c) for a,c in pairs if a in runs and c in runs}
for pair,res in comparisons.items():assert all(res.values()),(pair,res)
def timed(a,c):
 x,y=runs[a],runs[c];ks=['V5','V5local','V6','V7','V8','V9','V10']
 r5a=x['r5']['r5_compute_s'];r5b=y['r5'].get('r5_native_s',y['r5']['r5_compute_s'])
 stages={k:{'control_s':x['stages'][k]['ns']/1e9,'candidate_s':y['stages'][k]['ns']/1e9,'reduction_pct':100*(1-y['stages'][k]['ns']/x['stages'][k]['ns'])} for k in ks}
 return dict(control_qps=x['grade_qps'],candidate_qps=y['grade_qps'],difference_pct=100*(y['grade_qps']/x['grade_qps']-1),r5_pair_control_s=r5a,r5_pair_candidate_s=r5b,r5_pair_reduction_pct=100*(1-r5b/r5a),r5_cde_candidate_s=y['r5'].get('r5_cde_s'),stages=stages,combined_control_s=sum(x['stages'][k]['ns'] for k in ks)/1e9,combined_candidate_s=sum(y['stages'][k]['ns'] for k in ks)/1e9)
timing={a+'__'+c:timed(a,c) for a,c in [('fused90','r4790'),('fused60','r4760'),('repeatfused','r4790'),('repeatfused','owner90'),('r47control','r47repeat')] if a in runs and c in runs}
stat=dict(parent_commit='8ae834a6768a7b2712de3aa36e328d280f91564e',parent_archive_sha256='c6fd215b1e52f6e153ba7d9c587d1a6663c4cf601f52f0993a348db40403cce0',status='research_candidate_absolute_throughput_gate_not_met',distinct_real_quotes=158000,reference_runs=['fullcheck8','r47gap','r47check'],runs=runs,comparisons=comparisons,comparison_summary={k:{'exact':sum(v.values()),'total':len(v),'changed':[a for a,b in v.items() if not b]} for k,v in comparisons.items()},timing=timing,contracts={'R5':'two feature widths, both sides, 16 local lifecycle matrices and 8 lifecycle authorities; C/D selection preserved; one event-local pair and 64-tick maximum lag','V5':'five independent frozen trees, nineteen independent likelihood experts, static/context authority, finite adaptive likelihood/local authority, distinct thresholds; raw features and V5/local packet exact, one scalar static likelihood after authenticated equality','V6':'native score/group packet; distinct actual/perfect side projections and five group identities','V7':'native narrow/broad packet and all four soft memberships; exact frozen tree predictions and inherited linear scores','V8':'native independent two-mode robust/opportunity packet; separate frozen local heads, exact reference','V9':'unchanged already-native policy architecture','V10':'native paired score packet; three coefficient product families, one rank product per mode, original coverage/correction trees, 15 score packs, 19 thresholds, two route flips; continuous tolerance 3e-6 absolute + 3e-6 relative','tree_owner':'existing resident native bank only; direct scalar adapter caches integer model handles, no second native model owner','R5_numeric':'7e-6 absolute + 7e-6 relative continuous; all directions and diagnostics exact in reference runs'},limitations=['Whole-system artifact equality is not proof of exact policy equivalence on unseen populations; R5 and V10 continuous scores have bounded floating-point differences. V5–V8 score packets are reference exact on tested events.','Inherited compact V11 is an intentional trained approximation. Only authenticated model family 9 qualified; no change to prior causal family selection or broker calendar authorization.','The native packet functions still cross Python callback boundaries and use native NumPy/BLAS for frozen products; complete C++ ownership is pending. V9 was deliberately preserved.','Run time varies with scheduling and host load; all QPS results and diagnostics reported rather than picking the best trial.','The 120-second rolling ledgers, prior 125-second V17 counterfactual exception, finite one-hour adaptation for validated banks, and inherited unresolved V18–V21 decay are unchanged.','No new training, full 71,794,750 quote replay, independent walk-forward survivability, profitable performance, live authorization or MT5 qualification.'])
for t in ('r4790','r4760','r47repeat'):
 if t in runs:assert runs[t]['analog']['raw_teacher_banks_loaded']==0 and runs[t]['analog']['runtime_fit_calls']==0
(b/'receipts/r5_v5_v10_native_score_receipt.json').write_text(json.dumps(stat,indent=2)+'\n')
print(json.dumps({'comparisons':stat['comparison_summary'],'timing':stat['timing']},indent=2))
