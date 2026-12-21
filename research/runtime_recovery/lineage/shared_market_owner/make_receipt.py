"""Generate receipt from same-era baseline and operational runs."""
from pathlib import Path
import re,json,sys
import numpy as np
P=Path
root=P(sys.argv[1]).resolve();bundle=P(sys.argv[2]).resolve()
def path(name):return root/name/'lineage/native_source_graph'
def read(name,ext):return json.loads((path(name)/(name+'.'+ext+'.json')).read_text())
def compare(a,b):
 p=path(a);q=path(b);result={}
 for f in sorted(p.glob(a+'.*')):
  if f.suffix=='.json':continue
  g=q/f.name.replace(a+'.',b+'.')
  if f.suffix=='.npz':
   with np.load(f) as x,np.load(g) as y:
    assert x.files==y.files
    for k in x.files:result['projection.npz:'+k]=x[k].dtype==y[k].dtype and x[k].shape==y[k].shape and x[k].tobytes()==y[k].tobytes()
  else:result[f.name.removeprefix(a+'.')]=f.read_bytes()==g.read_bytes()
 assert len(result)==25
 return {'exact':sum(result.values()),'total':len(result),'changed':[k for k,v in result.items() if not v]}
def grade(v):
 log=(root/(v+'.log')).read_text()
 s=json.loads((path(v)/(v+'.json')).read_text())
 g={'quotes':s['quotes'],'candidates':s['candidates'],'issued':s['issued'],'fills':s['entries'],'settled':s['settled'],'end_balance_cents':s['end_balance_cents'],'qps':float(re.search(r'"end_to_end_qps": ([\d.]+)',log)[1]),'native_owner_step_s':read(v,'owner')['native_owner_step_s'],'rolling_geometry':[int(k) for k in re.search(r'ROLLING_GEOMETRY \[([^\]]+)\]',log)[1].split(',')]}
 if (path(v)/(v+'.market.json')).exists():g['market']=read(v,'market')
 if (path(v)/(v+'.hftshare.json')).exists():g['hftshare']=read(v,'hftshare')
 return g
runs={k:grade(k) for k in ['base90','base60','basegap','share2','final90','final60','finalgap','pair90','pair60','pairgap','pairrepeat']}
compare_pairs={a+'__'+b:compare(a,b) for a,b in [('base90','pair90'),('base60','pair60'),('basegap','pairgap'),('share2','final90'),('final90','pair90'),('final60','pair60'),('finalgap','pairgap'),('pair90','pairrepeat')]}
assert all(c['exact']==25 for k,c in compare_pairs.items() if not k.startswith('base'))
qc={}
for name in ['base90','base60','basegap']:
 data={}
 for line in (root/('qc_'+name+'.log')).read_text().splitlines():
  if not line:continue
  key=line.split()[0]
  data[key]={k:float(v) for k,v in re.findall(r'(\w+)=([0-9.eE+\-]+)',line)}
 for k in ['broad_common','compact_4h_oracle','source','delayed_source','V8','V9','V10']:assert data[k]['bad']==0
 qc[name]=data
x=np.fromfile(path('base90')/'base90.pred',dtype='i8').reshape(-1,6);y=np.fromfile(path('pair90')/'pair90.pred',dtype='i8').reshape(-1,6)
d={'lineage':'a3796e85bfa9269767d1c100d8fb41d7d955a8b0','runs':runs,'comparisons':compare_pairs,'oracle_checks':qc,'primary_changed_pred_columns':np.count_nonzero(x!=y,axis=0).tolist(),'derived_work_primary':{'legacy_active_window_steps':89905+90000,'shared_window_steps':90000,'legacy_suffix_quote_iterations':36153728,'shared_suffix_quote_iterations':9051153,'fourier_multiply_accumulations_avoided':59693760,'legacy_nominal_combined_peak_payload_upper_estimate_bytes':7240528,'new_nominal_combined_peak_payload_upper_estimate_bytes':1977720},'divergence_test':(root/'pairqc.log').read_text().strip(),'distinct_real_quotes':158000,'status':'RESEARCH_ONLY; throughput target not met; walk-forward and MT5 unqualified; negative research economics'}
(bundle/'receipts/shared_market_owner_receipt.json').write_text(json.dumps(d,indent=2)+'\n')
