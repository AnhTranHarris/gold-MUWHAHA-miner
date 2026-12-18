import os,sys,pathlib,json,numpy as np
from collections import Counter
D=pathlib.Path.cwd()/'work';sys.path[:0]=[str(D/'runtime/triple_ledger_cumulative'),str(D/'hold_wu01'),str(D/'lifecycle_population/warm_lifecycle')]
from hold_port import A,cache_hft
from stable_hft import scoped
P=D/'lifecycle_population/warm_lifecycle';R=P/'qc_ref30k';C=P/sys.argv[1]
def eq(a,b):return a.dtype==b.dtype and a.shape==b.shape and (a.tobytes()==b.tobytes() or (a.dtype.kind in 'fc' and np.array_equal(a,b,equal_nan=True)))
def arrays(a,b):return {k:(a[k].shape,b[k].shape) for k in a if k not in b or not eq(a[k],b[k])}
def arrfile(p):return dict(np.load(p,allow_pickle=False))
def mapped_early(p):
 x=arrfile(p);m=x['meta'];ix=sorted(range(len(m)),key=lambda i:tuple(m[i,:4]))
 out={k:(v[ix] if v.ndim and v.shape[0]==len(m) and not k.startswith('lane_') else v) for k,v in x.items() if not k.startswith('lane_')}
 for k,v in x.items():
  if k.startswith('lane_'):out[k]=np.array(sorted(tuple(m[i,:4]) for i in v),'i8').reshape(-1,4)
 return out
def mapped_account(p):
 x=arrfile(p);rec=x['records'];out={}
 for i,r in enumerate(rec): 
  prefix=f'{i}_';id_=str(tuple(r[:3]))
  for k in x:
   if k.startswith(prefix):out[id_+k[len(prefix):]]=x[k]
 out['records']=np.array(sorted(map(tuple,rec)),'i8').reshape(-1,7)
 for k in x:
  if k.startswith('lane_') and k.endswith('_paths'):
   name=str(x[k.replace('_paths','_key')]);out[name]=np.array(sorted(tuple(rec[i,:3]) for i in x[k]),'i8').reshape(-1,3)
 return out
def menu_packets(folder,canonical=False):
 q=np.memmap(D/'runtime/tl_range05_scratch/raw/month08.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:30000]
 prep=(A.prefix(q),dict(np.load(A.D/'model_8.npz')),dict(np.load(A.D/'persist_model_8.npz')),dict(np.load(A.D.parent/'HFT09/model_8.npz')))
 out={}
 for p in sorted((folder/'m08_30000_menus').glob('*.npz')):
  z=arrfile(p);f=z['fills'];s=z['side']
  if canonical:
   with scoped(True): z.update(cache_hft(q[:int(z['received_cutoff'])+1],f,s,8,True,prep))
  for i,key in enumerate(z['issued_index']):
   o7,h7=z['off7'][i:i+2];o9,h9=z['off9'][i:i+2];oa,ha=z['h7off'][[o7,h7]];oe,he=z['offE'][i:i+2]
   out[int(key)]=dict(fill=f[i],side=s[i],j7=z['j7'][o7:h7],ch7=z['ch7'][o7:h7],h7off=z['h7off'][o7:h7+1]-oa,h7act=z['h7act'][oa:ha],h7trend=z['h7trend'][o7:h7],h7pred=z['h7pred'][oa:ha],j9=z['j9'][o9:h9],score9=z['score9'][o9:h9],pred9=z['pred9'][o9:h9],mask9=z['mask9'][o9:h9],jE=z['jE'][oe:he],eventE=z['eventE'][oe:he],forecastE=z['forecastE'][oe:he])
 return out
a,b=arrfile(R/'native_outputs.npz'),arrfile(C/'native_outputs.npz');print('native files',len(a),len(b),'mismatched',arrays(a,b).keys())
bounded=not (C/'m08_30000_downstream_early.npz').is_file()
if not bounded:
 e1,e2=mapped_early(R/'m08_30000_downstream_early.npz'),mapped_early(C/'m08_30000_downstream_early.npz')
 c1,c2=mapped_account(R/'m08_30000_downstream_account.npz'),mapped_account(C/'m08_30000_downstream_account.npz')
def report(a,b):
 d=arrays(a,b);return {'ref_fields':len(a),'candidate_fields':len(b),'different':list(d),'extra':list(b.keys()-a.keys())}
v1=menu_packets(R);v2=menu_packets(C);v3=menu_packets(R,True)
def menudiff(a,b):
 diffs={k:[x for x in a[k] if not eq(a[k][x],b[k][x])] for k in a if k in b}
 return {'reference':len(a),'candidate':len(b),'identities_equal':a.keys()==b.keys(),'different_packets':sum(bool(v) for v in diffs.values()),'fields':dict(Counter(v for r in diffs.values() for v in r))}
roll={}
for k in ('actual_profit','loss'):
 z=a[k][-len(b[k]):] if len(b[k]) else a[k][:0]
 roll[k]=eq(z,b[k])
res={'rolling_resident_exact':roll,'trades_exact':(R/'trades.csv').read_bytes()==(C/'trades.csv').read_bytes(),'native':report(a,b),'early':report(e1,e2) if not bounded else 'separate bounded export parity','account':report(c1,c2) if not bounded else 'separate bounded export parity','menus_legacy':menudiff(v1,v2),'menus_canonical':menudiff(v3,v2)}
r1=json.load(open(R/'receipt.json'))['ln'];r2=json.load(open(C/'receipt.json'))['ln']
common=set(r1)&set(r2)-{'original_lifecycle_recipients','advanced_early_exit','advanced_account_survivability'}
res['stable_lifecycle_receipts_equal']=all(r1[k]==r2[k] for k in common)
x,y=(r['original_lifecycle_recipients'] for r in (r1,r2))
res['all_lifecycle_recipient_counts_equal']=all(x[k]==y[k] for k in set(x)&set(y))
print(json.dumps(res,indent=2));(C/'comparison.json').write_text(json.dumps(res,indent=2))
