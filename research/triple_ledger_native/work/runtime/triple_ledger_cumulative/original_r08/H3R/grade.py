"""Chronological bounded branch selection. All results are realized by native branch replays, not a full continuous selector."""
import ctypes as C, json, csv, hashlib, sys
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
P=json.loads((D/'plan.json').read_text()); contract=json.loads((D/'selector_contract.json').read_text())
rows=[];excluded=[];last=-1;checks=0
qpath=Path('/tmp/hg_entryfix/raw/month07.bin')
q=np.memmap(qpath,np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]),'r'); assert hashlib.file_digest(qpath.open('rb'),'sha256').hexdigest()=='2dead821ea2cca9089715c36bc6b06e8fe4fa3eefd7f13b1a0535ae5f5574bc8'
for p in sorted(P,key=lambda p:p['start']):
 d=D/'evidence'/p['id']; r=json.loads((d/'receipt.json').read_text()); r.update(id=p['id'],partition=p['partition']); assert len(r['branches'])==3
 arr={}
 for v in [r['base'],r['capture'],*r['branches']]:
  name=v['name']; z=np.load(d/(name+'.npz'),allow_pickle=False); f,s,o,st,diag=[z[k] for k in ['f','s','o','state','diag']]; arr[name]=(f,s,o,st,diag)
  u=o[:,14]>0;j=o[u,1]; x=o[u,5]; assert (j>=f[u]).all() and (j<=r['last_quote']).all(); assert np.array_equal(x,o[u,16]*np.where(s[u],q['b'][f[u]]-q['a'][j]-2,q['b'][j]-q['a'][f[u]]-2));assert x.sum()==v['net_cents']==round(st[0]-r['capital']*100);assert x[x<0].sum()==-v['gross_loss_cents'] and x[x>0].sum()==v['gross_profit_cents'];assert len(x)==v['closed'];assert hashlib.file_digest((d/(name+'_episodes.bin')).open('rb'),'sha256').hexdigest()==v['episode_sha256'];checks+=1
 assert all(np.array_equal(a,b) for a,b in zip(arr['control'],arr['capture']))
 i,j=r['target']; f,s,o,_,_=arr['control']; assert q['t'][j]==r['target_time'] and r['end_time']==q['t'][r['last_quote']]; assert r['capture']['features']==r['features'];
 for b in r['branches']:
  assert b['snapshot']==r['capture']['snapshot'] and b['features']==r['features']; fa,sa,oa,_,_=arr[b['name']]; assert np.array_equal(f,fa) and np.array_equal(s,sa);past=(o[:,14]>0)&(o[:,1]<j);assert np.array_equal(oa[past],o[past]) and np.array_equal(oa[f<j,0],o[f<j,0]);assert oa[i,5]-o[i,5]==b['target_delta_cents'];assert b['net_cents']-r['base']['net_cents']==b['net_delta_cents']==b['target_delta_cents']+b['downstream_delta_cents'];assert b['gross_profit_delta_cents']+b['gross_loss_avoided_cents']==b['net_delta_cents']
 if r['first_quote']<=last:excluded.append(p['id']);continue
 last=r['last_quote'];rows.append(r)
lib=C.CDLL(sys.argv[1]);lib.hr_reset.argtypes=[];lib.hr_add.argtypes=[C.c_int]*4+[C.c_int64]*2+[C.c_void_p]*2;lib.hr_add.restype=C.c_int;lib.hr_choose.argtypes=[C.c_int,C.c_int,C.c_int64,C.c_void_p,C.c_double,C.c_int,C.c_int,C.c_void_p];lib.hr_choose.restype=C.c_int
keys=['target_delta_cents','downstream_delta_cents','gross_loss_avoided_cents','gross_profit_delta_cents','min_equity_delta_cents','drawdown_improvement_pct','admission_delta']
def add(r,b,book):
 x=np.ascontiguousarray(r['features'],'f4');y=np.ascontiguousarray([b[k] for k in keys],'f8');assert lib.hr_add(book,r['side'],b['variant'],r['capture']['snapshot'][11],r['target_time'],r['end_time'],x.ctypes.data,y.ctypes.data)==1

def choose(r,mode,mask,when=None):
 x=np.ascontiguousarray(r['features'],'f4');out=np.zeros(36,'f8');a=lib.hr_choose(r['side'],r['capture']['snapshot'][11],r['target_time'] if when is None else when,x.ctypes.data,r['loss_weight'],mode,mask,out.ctypes.data);assert a in [0,7,9,10];return a,out.tolist()
# Explicit future-mutation test: future samples must not change a prediction; maturity exactly now is also excluded.
lib.hr_reset();r=rows[0];a,o=choose(r,2,3);add(r,r['branches'][1],0);assert choose(r,2,3)==(a,o);assert choose(r,2,3,r['end_time'])==(a,o)
# Direction isolation and duplicate protection.
x=np.ascontiguousarray(r['features'],'f4');y=np.ascontiguousarray([r['branches'][1][k] for k in keys],'f8');assert lib.hr_add(0,r['side'],9,r['capture']['snapshot'][11],r['target_time'],r['end_time'],x.ctypes.data,y.ctypes.data)==0
assert lib.hr_choose(1-r['side'],r['capture']['snapshot'][11],r['end_time']+1,x.ctypes.data,1.,2,3,np.zeros(36,'f8').ctypes.data)==0
train=[r for r in rows if r['partition']=='discovery'];test=[r for r in rows if r['partition']=='evaluation'];assert train[-1]['end_time']<test[0]['target_time']; grades=[];decisions=[]
for name,mode,mask,adapt in contract['variants']:
 lib.hr_reset(); counts=[0,0]
 for r in train:
  a=(7,9,10)[counts[r['side']]%3];counts[r['side']]+=1
  for b in r['branches']:add(r,b,0 if b['variant']==a else 1)
 for r in test:
  a,est=choose(r,mode,mask);b=next((b for b in r['branches'] if b['variant']==a),None)
  v={k:b[k] if b else 0 for k in keys}; v.update(name=name,id=r['id'],side=r['side'],policy=a,net_delta_cents=v[keys[0]]+v[keys[1]],net_cents=r['base']['net_cents']+v[keys[0]]+v[keys[1]],ending_balance_cents=r['base']['ending_balance_cents']+v[keys[0]]+v[keys[1]],base_net_cents=r['base']['net_cents'],predictions=est)
  decisions.append(v)
  if adapt:
   for alt in r['branches']:add(r,alt,0 if alt['variant']==a else 1)
 for side in [-1,0,1]:
  g=[v for v in decisions if v['name']==name and (side==-1 or v['side']==side)]; grades.append(dict(name=name,side=side,windows=len(g),active=sum(v['policy']!=0 for v in g),better=sum(v['net_delta_cents']>0 for v in g),worse=sum(v['net_delta_cents']<0 for v in g),net_delta_cents=sum(v['net_delta_cents'] for v in g),gross_loss_avoided_cents=sum(v['gross_loss_avoided_cents'] for v in g),target_delta_cents=sum(v['target_delta_cents'] for v in g),downstream_delta_cents=sum(v['downstream_delta_cents'] for v in g),ending_balance_cents=sum(v['ending_balance_cents'] for v in g)))
# Native single-policy comparators and retrospective envelope, no selection by future.
for k in [0,7,9,10]:
 bs=[next((b for b in r['branches'] if b['variant']==k),None) for r in test]; grades.append(dict(name=f'control_{k}',side=-1,windows=len(test),active=sum(b is not None for b in bs),better=sum(b is not None and b['net_delta_cents']>0 for b in bs),worse=sum(b is not None and b['net_delta_cents']<0 for b in bs),net_delta_cents=sum(b['net_delta_cents'] for b in bs if b),gross_loss_avoided_cents=sum(b['gross_loss_avoided_cents'] for b in bs if b),target_delta_cents=sum(b['target_delta_cents'] for b in bs if b),downstream_delta_cents=sum(b['downstream_delta_cents'] for b in bs if b),ending_balance_cents=sum(r['base']['ending_balance_cents'] for r in test)+sum(b['net_delta_cents'] for b in bs if b)))
for name,data in [('grades.csv',grades),('decisions.csv',[{k:v for k,v in r.items() if k!='predictions'} for r in decisions])]:
 with (D/name).open('w') as f:wr=csv.DictWriter(f,fieldnames=list(data[0]));wr.writeheader();wr.writerows(data)
report=dict(verified_native_replays=checks,accepted_discovery=[r['id'] for r in train],accepted_evaluation=[r['id'] for r in test],excluded=excluded,causal_checks=['future label excluded','exact maturity excluded','duplicate rejected','direction isolation'],retrospective_best_net_delta_cents=sum(max(0,*[b['net_delta_cents'] for b in r['branches']]) for r in test),target_improves_account_worsens=sum(b['target_delta_cents']>0 and b['net_delta_cents']<0 for r in rows for b in r['branches']),target_worsens_account_improves=sum(b['target_delta_cents']<0 and b['net_delta_cents']>0 for r in rows for b in r['branches']),grades=grades)
(D/'grade_receipt.json').write_text(json.dumps(report,indent=2));(D/'decision_predictions.json').write_text(json.dumps(decisions,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='grades'},indent=2));print(*[g for g in grades if g['side']==-1],sep='\n')
