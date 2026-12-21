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
 if 'R46_COMPACT_RECEIPT ' in s:j['analog']=json.loads(re.search(r'R46_COMPACT_RECEIPT (\{[^\n]+\})',s).group(1))
 if 'NATIVE_LANE_QC ' in s:j['lane_qc']=json.loads(re.search(r'NATIVE_LANE_QC (\{[^\n]+\})',s).group(1))
 j['log_sha256']=hashlib.sha256(s.encode()).hexdigest()
 return j
tags=sys.argv[3:];runs={t:run(t) for t in tags}
pairs=[('parent90','compact90'),('compact90','compactcheck'),('parent60','compact60'),('parentgap','compactgap'),('parent90','fused90'),('compact90','fused90'),('fused90','fusedcheck'),('parent60','fused60'),('parentgap','fusedgap'),('compactgap','fusedgap'),('check8k','fused8k'),('repeatparent','repeatfused')]
comparisons={a+'__'+c:compare(a,c) for a,c in pairs if a in runs and c in runs}
target='fused' if 'fused90' in runs else 'compact'
def timed(a,c):
 x,y=runs[a],runs[c];return dict(original_qps=x['grade_qps'],new_qps=y['grade_qps'],end_to_end_change_percent=100*(y['grade_qps']/x['grade_qps']-1),original_v11_s=x['stages']['V11']['ns']/1e9,new_v11_s=y['stages']['V11']['ns']/1e9,v11_reduction_pct=100*(1-y['stages']['V11']['ns']/x['stages']['V11']['ns']))
train=json.loads((b/'lineage/v11_compact_analog/training_receipt.json').read_text());pre=json.loads((b/'lineage/v11_compact_analog/prior_geometry_receipt.json').read_text());micro=json.loads((b/'lineage/v11_compact_analog/native_validation.json').read_text())
per_query_old=896*136;per_query_new=96*136+48*96+14*48+14*136
stat=dict(parent_commit='e4ff9dd22a06833331cf330e6199d826dcb1b7b0',parent_archive_sha256='91402f13e65400e0c1b0970f604fed5774108536188eef4a4b4361352e285fbc',status='research_candidate_not_live_qualified',selected=target,runs=runs,comparisons=comparisons,comparison_summary={k:{'exact':sum(v.values()),'total':len(v),'changed':[a for a,b in v.items() if not b]} for k,v in comparisons.items()},distinct_real_quotes=158000,training=dict(received_geometry_queries=sum(x['queries'] for x in pre['queries']),fit_months=train['real_fit_months'],validation_month=train['real_validation_month'],cutoff_ms=train['causal_cutoff_ms'],training_receipt='lineage/v11_compact_analog/training_receipt.json',prior_geometry_receipt='lineage/v11_compact_analog/prior_geometry_receipt.json',rejected_synthetic_only=True),cost=dict(teacher_bytes=micro['raw_bank_bytes'],student_bytes=micro['model_coefficient_bytes'],byte_reduction_pct=100*(1-micro['model_coefficient_bytes']/micro['raw_bank_bytes']),old_coordinate_products_per_specialist_query=per_query_old,new_weight_products_per_specialist_query=per_query_new,old_products_on_90k=per_query_old*runs[target+'90']['analog']['independent_queries'],new_products_on_90k=per_query_new*runs[target+'90']['analog']['independent_queries'],qualification='coordinate multiplication count, not actual CPU instructions; excludes original weighting/normalizers and student tanh or other V11 heads',isolated_speedup=micro['speedup']),timing={k:timed(a,c) for k,a,c in [('compact90','parent90','compact90'),('compact60','parent60','compact60'),('fused90','parent90','fused90'),('fused60','parent60','fused60'),('repeat','repeatparent','repeatfused')] if a in runs and c in runs},limitations=['This is intentional teacher-function approximation, not exact analog prediction equivalence. Pre-September held-out geometry was used for early stopping; September quotes not in training or model selection. This is teacher fidelity, not walk-forward market profitability.','The inherited R46 direct BUY/SELL flip thresholds for family 9 are all +inf; exact R46 standalone flip agreement therefore is not evidence of exact directional judgement. R47 disagreement/consensus and R48/R49 continuous score differences independently compared.','Frozen raw banks excluded from normal in-memory inference and never used as runtime fallback. The protected archive is still available at startup for model authentication and separately authorized audit. Family 9 only, no new date authorization.','Prior V14/V15 native QC and memory contracts inherited. V15 125s counterfactual, V18–V21 older adaptive influence and source fallback remain.','No full 71,794,750 quote replay, independent walk-forward survivability, profitable execution, 30k QPS qualification or MT5 deployment.'])
for t in tags:
 if re.fullmatch(r'(compact|fused)(90|60)',t):assert runs[t]['analog']['raw_teacher_banks_loaded']==0 and runs[t]['analog']['runtime_fit_calls']==0
(b/'receipts/v11_compact_analog_receipt.json').write_text(json.dumps(stat,indent=2)+'\n')
print(json.dumps({'comparisons':stat['comparison_summary'],'timing':stat['timing'],'cost':stat['cost']},indent=2))
