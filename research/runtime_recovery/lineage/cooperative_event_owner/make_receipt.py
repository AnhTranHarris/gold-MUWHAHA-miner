"""Seal exact replay and causal-memory measurements from the separately staged runner outputs."""
import ast,json,re,sys,hashlib
from pathlib import Path
import numpy as np
w=Path(sys.argv[1]).resolve();b=Path(__file__).resolve().parents[2]
def pipeline(tag):return w/tag/'lineage/native_source_graph'
def compare(a,c):
 p=pipeline(a);q=pipeline(c);checks={}
 for f in sorted(p.glob(a+'.*')):
  if f.suffix=='.json':continue
  g=q/f.name.replace(a+'.',c+'.')
  if f.suffix=='.npz':
   x=np.load(f);y=np.load(g)
   for k in x.files:checks[f.name.removeprefix(a+'.')+':'+k]=x[k].tobytes()==y[k].tobytes()
  else:checks[f.name.removeprefix(a+'.')]=f.read_bytes()==g.read_bytes()
 assert len(checks)==25 and all(checks.values()),(a,c,checks)
 return checks
def run(tag):
 s=(w/(tag+'.log')).read_text()
 m=json.loads((pipeline(tag)/(tag+'.json')).read_text())
 src=json.loads((pipeline(tag)/(tag+'.source.json')).read_text())
 r=dict(metrics=m,grade_qps=float(re.search(r'"end_to_end_qps": ([\d.]+)',s).group(1)),authorization=json.loads(re.search(r'EXECUTION_AUTHORIZATION (\{[^\n]+\})',s).group(1)),source_contract={k:src[k] for k in ('coverage','fit_called','retrospective_direction','external_offer_rows_supplied','original_fallback_used')})
 r['stages']={k:{'calls':int(n),'ns':int(t)} for k,n,t in re.findall(r'UPSTREAM_PROFILE (\w+) calls=(\d+) ns=(\d+)',s)}
 r['retention']={k:{a:int(v) for a,v in re.findall(r'(\w+)=(\d+)',z)} for k,z in re.findall(r'(COOPERATIVE_\w+) ([^\n]+)',s)}
 if 'GRAPH_MEMORY ' in s:r['inner_graph']=ast.literal_eval(re.search(r'GRAPH_MEMORY (\{[^\n]+\})',s).group(1))
 if 'NATIVE_LANE_QC ' in s:r['lane_qc']=json.loads(re.search(r'NATIVE_LANE_QC (\{[^\n]+\})',s).group(1))
 return r
tags=('control90','trial90','trial60','trialgap','final90','finalcheck','final60','finalgap','repeat_parent','repeat_candidate')
runs={tag:run(tag) for tag in tags}
cs={a+'__'+c:compare(a,c) for a,c in [('control90','final90'),('control90','finalcheck'),('trial60','final60'),('trialgap','finalgap'),('repeat_parent','repeat_candidate')]}
r=runs['final90']['retention'];rows=[r[f'COOPERATIVE_V{i}'] for i in range(17,22)];event=r['COOPERATIVE_EVENTS']
issued=sum(x['issued'] for x in rows)+event['issued'];matured=sum(x['mature'] for x in rows)+event['teacher_issued']
old=sum(x['issued']*x['row_bytes'] for x in rows);new=sum(x['resident']*x['row_bytes'] for x in rows)
out=dict(status='research_candidate_not_promoted_throughput_regressed',parent_commit='39c9d329ccb9a5e89f3a9a9064a9ec76d2160427',parent_archive_sha256='05f8d31d5c922fd770ccffbd58b0988335f9df7706287fefa218487fa57357c6',distinct_real_quotes=158000,
 runs=runs,comparisons=cs,units={'peaks':'3429 exact old V8 and V11 vs shared witness comparisons','graph_memory':(w/'postgraph/test_graph.log').read_text().strip()},
 source_storage=dict(issued=issued,matured=matured,removed_lane_ordinal_insertions=6*issued+30*matured,removed_lane_ordinal_payload_bytes=8*(6*issued+30*matured),v17_v21_unbounded_payload_bytes_estimate=old,v17_v21_resident_payload_bytes=new,percent_reduction=100*(1-new/old),qualification='record counts times candidate sizeof; not process RSS, capacities, or all state'),
 limitations=['Both fresh 90k A/B runs show end-to-end QPS regression in final candidate; no throughput promotion. 60k is slower or faster across different runs; not a controlled parent/candidate A/B.','V17 inherited 125-second counterfactual branch plus 2-second receipt grace: legitimate specialist evidence; not ledger retention. Fresh V17 mature route sample absent at tested endpoint; all inner V17 branch outputs compared by unit oracle, and strict guard remains.','V18 and V19–V21 inherited adaptive decays still persist beyond one hour; compact raw source storage is not strict finite influence.','Source contract original fallback flag remains true in inherited runner, not claimed removed here. Source ID9 frozen model authorization remains pinned; no arbitrary-date qualification.','71,794,750 quotes full population, independent walk-forward, profitability and MT5 deployment unqualified. Starting $500, 90k and 60k end at $360.45 and $337.90 respectively.'])
(b/'receipts/cooperative_event_owner_receipt.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'storage':out['source_storage'],'qps':{k:v['grade_qps'] for k,v in runs.items()},'comparisons':len(cs)},indent=2))
