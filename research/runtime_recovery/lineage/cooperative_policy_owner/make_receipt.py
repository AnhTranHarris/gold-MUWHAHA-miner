"""Grade exact outputs and full native callback checksum receipts. Run outside bundle."""
from pathlib import Path
import ast,sys,re,json
import numpy as np
root=Path(sys.argv[1]);bundle=Path(sys.argv[2])
def log(v):return (root/(v+'.log')).read_text()
def path(v):return root/v/'lineage/native_source_graph'
def compare(a,b):
 checks={}
 for f in sorted(path(a).glob(a+'.*')):
  if f.suffix=='.json':continue
  g=path(b)/f.name.replace(a+'.',b+'.')
  if f.suffix=='.npz':
   with np.load(f) as x,np.load(g) as y:
    assert x.files==y.files
    for k in x.files:checks[f'{f.name.removeprefix(a+".")}:{k}']=x[k].dtype==y[k].dtype and x[k].shape==y[k].shape and x[k].tobytes()==y[k].tobytes()
  else:checks[f.name.removeprefix(a+'.')]=f.read_bytes()==g.read_bytes()
 assert len(checks)==25 and all(checks.values()),(a,b,[k for k,v in checks.items() if not v])
 return {'exact':sum(checks.values()),'total':len(checks),'fields':list(checks)}
def receipt(v):
 s=json.loads((path(v)/(v+'.json')).read_text())
 l=log(v)
 data={k:s[k] for k in ('quotes','candidates','issued','entries','settled','end_balance_cents')}
 data.update(end_to_end_qps=float(re.search(r'"end_to_end_qps": ([\d.]+)',l)[1]),native_owner_step_s=float(re.search(r'"native_owner_step_s": ([\d.]+)',l)[1]))
 data['upstream']={name:{'calls':int(c),'ns':int(ns)} for name,c,ns in re.findall(r'UPSTREAM_PROFILE (\w+) calls=(\d+) ns=(\d+)',l)}
 if 'POLICY_GRAPH_WORK ' in l:data['graph_work']=ast.literal_eval(re.search(r'POLICY_GRAPH_WORK (.*)',l)[1])
 if 'PAIRED_SENSING ' in l:data['paired_sensing']={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',re.search(r'PAIRED_SENSING (.*)',l)[1])}
 return data
runs={k:receipt(k) for k in ('base90','base60','basegap','qc90','qc60','qcgap','qcrepeat')}
comparisons={a+'__'+b:compare(a,b) for a,b in [('base90','qc90'),('base60','qc60'),('basegap','qcgap'),('qc90','qcrepeat')]}
names=['V17 static','V17 policy','V17 teacher','V18 policy','V18 teacher','V19 frame','V20 frame','V21 frame','V21 target']
witness={}
for n in ('90','60','gap'):
 p=ast.literal_eval(re.search(r'POLICY_WITNESS (.*)',log('auditparent'+n))[1])
 q=ast.literal_eval(re.search(r'POLICY_WITNESS (.*)',log('auditcandidate'+n))[1])
 assert p==q and len(p)==len(names)
 witness[n]={k:{'events':pair[0],'ordered_checksum':str(pair[1])} for k,pair in zip(names,p)}
pr=runs['qc90'];pre=runs['base90'];graph=pr['graph_work'];sense=pr['paired_sensing']
work={'source_quote_view_advances_before':5*pr['quotes'],'source_quote_view_advances_after':pr['quotes'],'v18_issued_or_matured_dispatches_before':pre['upstream']['V18']['calls'],'v18_issued_or_matured_dispatches_after':pr['upstream']['V18']['calls'],'v19_v20_duplicate_flow_steps_avoided':3*(pr['quotes']-1),'paired_sensing_updates_before':2*sense['updates'],'paired_sensing_updates_after':sense['updates'],'paired_features_reused':sense['reuses'],'v17_value_prefix_multiply_accumulations_avoided':graph['prefix_reuses']*211*4,'v17_branch_convergences':graph['branch_converged'],'v17_remaining_branch_visits':graph['branch_visits'],'v21_cached_norm_uses':graph['norm_matches']}
out={'checkpoint':'cooperative_policy_owner_20261221','predecessor_commit':'739a9c49df033310f168980e8c45f87193dbbabf','runs':runs,'comparisons':comparisons,'native_boundary_witnesses':witness,'distinct_real_quotes':158000,'primary_work':work,'status':'RESEARCH_ONLY; throughput gate unmet, variable cross-window throughput; walk-forward and MT5 unqualified; negative research economics','audit_scope':'Native ordered exact byte checksums, 9 boundaries per replay; not all internal admit or V19/V20 matured fields independently witnessed. Output QC includes 25 exact final fields per run.','timing_scope':'Single-worker end-to-end measured on same authentic tape slices; no timing data from instrumented witness runs.'}
(bundle/'receipts/cooperative_policy_owner_receipt.json').write_text(json.dumps(out,indent=2)+'\n')
print('Output comparisons:',sum(v['exact'] for v in comparisons.values()),'callback checksum matches:',sum(len(v) for v in witness.values()),'work:',work)
