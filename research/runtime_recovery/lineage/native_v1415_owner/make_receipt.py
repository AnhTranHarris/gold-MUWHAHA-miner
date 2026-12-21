"""Build evidence ledger from measured authentic replays, never assume equivalence."""
import ast,hashlib,json,re,sys
from pathlib import Path
import numpy as np
w=Path(sys.argv[1]).resolve();bundle=Path(__file__).resolve().parents[2]
def pipeline(tag):return w/tag/'lineage/native_source_graph'
def compare(a,b):
 p,q=pipeline(a),pipeline(b);checks={}
 for f in sorted(p.glob(a+'.*')):
  if f.suffix=='.json':continue
  g=q/f.name.replace(a+'.',b+'.')
  if f.suffix=='.npz':
   x=np.load(f);y=np.load(g);assert x.files==y.files
   for k in x.files:checks[f.name.removeprefix(a+'.')+':'+k]=x[k].tobytes()==y[k].tobytes()
  else:checks[f.name.removeprefix(a+'.')]=f.read_bytes()==g.read_bytes()
 assert len(checks)==25 and all(checks.values()),(a,b,checks)
 return checks
def run(tag):
 s=(w/(tag+'.log')).read_text()
 m=json.loads((pipeline(tag)/(tag+'.json')).read_text())
 src=json.loads((pipeline(tag)/(tag+'.source.json')).read_text())
 red=json.loads(re.search(r'UPSTREAM_REDESIGN (\{[^\n]+\})',s).group(1))
 r=dict(metrics=m,grade_qps=float(re.search(r'"end_to_end_qps": ([\d.]+)',s).group(1)),authorization=json.loads(re.search(r'EXECUTION_AUTHORIZATION (\{[^\n]+\})',s).group(1)),source_contract={k:src[k] for k in ('coverage','fit_called','retrospective_direction','external_offer_rows_supplied','original_fallback_used')},python_records={k:v for k,v in red['bounded_memory'].items() if k.startswith(('v14','v15'))},fusion_counts={k:v for k,v in red['v5_v15_fusion'].items() if k.startswith(('v14','v15'))})
 r['stages']={k:{'calls':int(n),'ns':int(t)} for k,n,t in re.findall(r'UPSTREAM_PROFILE (\w+) calls=(\d+) ns=(\d+)',s)}
 r['native']={k:{a:int(v) for a,v in re.findall(r'(\w+)=(\d+)',z)} for k,z in re.findall(r'(NATIVE_V1[45]) ([^\n]+)',s)}
 if 'NATIVE_LANE_QC ' in s:r['lane_qc']=json.loads(re.search(r'NATIVE_LANE_QC (\{[^\n]+\})',s).group(1))
 r['log_sha256']=hashlib.sha256(s.encode()).hexdigest()
 return r
tags=sys.argv[2:] or ['base90','qc8k','final90','finalcheck','parent90']
r={tag:run(tag) for tag in tags}
pairs=[('base90','final90'),('base90','finalcheck'),('parent90','final90'),('basegap','finalgap'),('base60','final60')]
checks={a+'__'+b:compare(a,b) for a,b in pairs if a in r and b in r}
assert len(checks)>=2
b,c=r['base90'],r['final90'];n=c['native']
assert all(v==0 for v in c['python_records'].values())
assert set(n)=={'NATIVE_V14','NATIVE_V15'}
assert all(x['duplicate_teacher_rows']==0 for x in n.values())
assert all(x['reference_checks']==x['policies']+x['teachers']+x['finals'] for x in r['finalcheck']['native'].values())
assert r['finalcheck']['lane_qc']['V15']['teachers']['active_sample_ordinals']>0
old=sum(b['stages'][v]['ns'] for v in ('V14','V15'));new=sum(c['stages'][v]['ns'] for v in ('V14','V15'))
removed=sum(x['policies']+x['teachers']+x['finals'] for x in n.values())
qps_gain=100*(c['grade_qps']/b['grade_qps']-1)
p=r.get('parent90')
oldqps=p['grade_qps'] if p else None
out=dict(status='validated_research_candidate_absolute_throughput_gate_not_met',
 parent_commit='d3e7d8e6b77ccd4fbbf2d1f265bdcb0929b0e60f',parent_archive_sha256='a2b27b075915d3c87a52b03405761371b5559a3134ab98bf82cd0379e71b4869',
 protected_r4_commit='39c9d329ccb9a5e89f3a9a9064a9ec76d2160427',runs=r,comparisons=checks,
 work_eliminated={'previous_python_policy_and_teacher_callbacks':removed,'previous_python_duplicate_rows_created':sum(x['policies'] for x in n.values()),'new_python_policy_and_teacher_callbacks':0,'previous_v14_v15_stage_ns':old,'new_v14_v15_stage_ns':new,'stage_reduction_percent':100*(1-new/old),'stage_speedup':old/new,'end_to_end_gain_percent':qps_gain,'r4_parent_grade_qps':oldqps,'absolute_target_qps':30000},
 distinctions=['Native routes retain independent 8 V14 and 12 V15 policy slots per mode, all thresholds and separate directional rules; no specialist removed or combined.','Native state and reference are instantiated independently; teacher comparisons use absolute 2e-7 plus relative 3e-7 tolerance for float transcendental expressions; trading artifacts compared bitwise, including two projections.','Original V14 shadow and V15 delayed counterfactual teaching preserved. V15 existing 125-second decision embargo not a ledger horizon.','Only normal connected execution eliminates Python policy/teacher duplicates; audit invokes reference and retains its bounded records. Frozen inference callbacks unchanged.','V18 and V19–V21 adaptive decays still carry older influence; source fallback and ID9 date eligibility persist. Full population, MT5, profitability, and independently blind walk-forward are not certified.'])
(bundle/'receipts/native_v1415_receipt.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'qps':{k:v['grade_qps'] for k,v in r.items()},'checks':len(checks),'eliminated':out['work_eliminated']},indent=2))
