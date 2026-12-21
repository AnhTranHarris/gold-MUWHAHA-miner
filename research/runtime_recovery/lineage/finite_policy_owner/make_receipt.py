"""Produce candid before/after evidence; intentional behavior changes are not parity failures."""
import ast,json,re,sys
from pathlib import Path
import numpy as np
root,bundle=map(Path,sys.argv[1:])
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
 assert len(checks)==25
 return {'exact':sum(checks.values()),'total':len(checks),'changed':[k for k,v in checks.items() if not v]}
def receipt(v):
 s=json.loads((path(v)/(v+'.json')).read_text());l=log(v)
 d={k:s[k] for k in ('quotes','candidates','issued','entries','settled','end_balance_cents')}
 d.update(end_to_end_qps=float(re.search(r'"end_to_end_qps": ([\d.]+)',l)[1]),native_owner_step_s=float(re.search(r'"native_owner_step_s": ([\d.]+)',l)[1]))
 d['upstream']={name:{'calls':int(c),'ns':int(ns)} for name,c,ns in re.findall(r'UPSTREAM_PROFILE (\w+) calls=(\d+) ns=(\d+)',l)}
 d['graph_work']=ast.literal_eval(re.search(r'POLICY_GRAPH_WORK (.*)',l)[1])
 d['route_work']=json.loads(re.search(r'FINITE_ROUTE (.*)',l)[1])
 return d
names=('base90','base60','basegap','v17run','route90','ship90','ship60','shipgap','shiprep')
runs={n:receipt(n) for n in names}
pairs=[('base90','v17run'),('base90','route90'),('base90','ship90'),('base60','ship60'),('basegap','shipgap'),('ship90','shiprep'),('qc90','ship90')]
checks={a+'__'+b:compare(a,b) for a,b in pairs}
assert checks['ship90__shiprep']['exact']==25 and checks['base90__v17run']['exact']==25 and checks['base90__route90']['exact']==25
for n in ('ship90','ship60','shipgap','shiprep'):
 assert '"fit_called": false' in log(n) and '"future_direction": false' in log(n) and int(re.search(r'"max_open": (\d+)',log(n))[1])<=1 and 'external_historical_offers": 0' in log(n)
out={'checkpoint':'finite_policy_graph_20261221','predecessor_commit':'3f63e3ae3f983f675357bfa587b2ef90e93fbb55','runs':runs,'comparisons':checks,'distinct_real_quotes':158000,'unit_quality':{'v17_oracle_sequences':20000,'route_initial_prefix_integer_coordinates':24710,'route_immature_label_mutation_coordinates':84240,'route_long_gap_fresh_state_parity':3,'finite_moment_checks':151168},'status':'RESEARCH_ONLY; absolute 30k gate unmet; no MT5 or independent walk-forward qualification','timing_scope':'Same-session end-to-end, single-worker, same three source ranges; repeat timings vary; no claims of stable speedup. Earlier intermediate timings are retained as records, not timing of final build.','behavior':'Five-second and sixty-second aggregate expiry plus elapsed-hour recursive market renewals intentionally change source evidence. The trading economics remain negative in tested economic segments. No new raw archive, no fitted model changes, no quote subsampling. Indirect influence through inherited feature/label/context generation and full research tape footprint not completely qualified. V15 remains a separate 90s counterfactual scan with inherited 125s teacher embargo.'}
(bundle/'receipts/finite_policy_graph_receipt.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'comparisons':checks,'qps':{k:round(v['end_to_end_qps'],2) for k,v in runs.items()},'balances':{k:v['end_balance_cents'] for k,v in runs.items()}},indent=2))
