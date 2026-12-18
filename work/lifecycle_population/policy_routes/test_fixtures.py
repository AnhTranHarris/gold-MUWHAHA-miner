"""Frozen source fixtures, all nine bundles; true source arrays, no new training.
Run independent original policy at each selected causal frontier."""
import os,sys,time,json
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
os.environ['TL_ROUTE_PARITY']='1'
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative';A=D.parent.parent/'native_profit_baseline'
sys.path[:0]=[str(D.parent),str(W),str(A/'wu02')]
import numpy as np
from policy_routes import direct as q
from v9_source import OriginalV9
from v10_source import OriginalV10
from v11_source import OriginalV11
from v11_event_source import OriginalEvents
v9=OriginalV9(W/'original_v9');v10=OriginalV10(W/'original_v10');v11=OriginalV11(W/'original_v11');ev=OriginalEvents(W/'original_v11')
f9,f10,f11,fe=[np.load(W/(v+'_fixture_capture.npz')) for v in ('v9','v10','v11','v11_event')]
r=f9['r'];e=fe['e'];assert np.array_equal(r['f'],f10['r']['f']) and np.array_equal(r['f'],f11['r']['f'])
def pack(a):return np.ascontiguousarray(a,'f4')
def received(r,i):
 z=r[:i+1].copy();now=z['dt'][-1]
 # No future path available to source learner, including the provisional row.
 f=z['t']+32000>now;z['y'][f]=0;z['valid'][f]=0;z['t'][-1]=now
 return z
def calls(n):return sorted(set(range(min(12,n)))|set(range(12,n,9))|{n-1})
nchecks=0
for m in range(1,10):
 t=time.perf_counter()
 p9=np.ascontiguousarray(f9['parent'],'i4');st9=v9.static(m,f9['X'],f9['geo']);s9=np.ascontiguousarray(np.column_stack((st9[:,483:503],st9[:,922:942])),'f8')
 p10=pack(f10['parent']);st10=v10.static(m,f10['r'],p10,f10['X'],f10['V9'],f10['geo'])
 s10=pack(np.column_stack([np.column_stack((st10[:,98+563*k+422:98+563*k+542],st10[:,98+563*k+561:98+563*k+563])) for k in (0,1)]))
 p11=pack(f11['parent']);st11=v11.static(m,f11['r'],p11,f11['V10'],f11['geo']);s11=pack(np.column_stack([np.column_stack((st11[:,881+160*k+148:881+160*(k+1)],st11[:,877:881])) for k in (0,1)]))
 for i in calls(len(r)):
  rr=received(r,i);path=f9['path'][:i+1].copy();path[rr['valid']==0]=0
  q.v9(v9,m,rr,p9[:i+1],s9[:i+1],path)
  q.v10(v10,m,received(f10['r'],i),p10[:i+1],s10[:i+1])
  q.v11(v11,m,received(f11['r'],i),p11[:i+1],s11[:i+1])
  nchecks+=130
 # Native/event input matrices are chronological, with independent streams.
 A=ev.static(m,e['reason'],fe['eg']);ns=[];es=[]
 for k in (0,1):
  b=np.where(p10[:,2*k]>=0,p10[:,2*k],p10[:,2*k+1]>0);sc=st10[:,98+563*k+494:98+563*k+496]
  ns.append(np.column_stack((b,p10[:,2*k],sc)));es.append(A[:,71+30*k+10:71+30*k+16])
 ns=pack(np.column_stack(ns));es=pack(np.column_stack(es))
 order=sorted([(int(f),0,i) for i,f in enumerate(r['f'])]+[(int(f),1,i) for i,f in enumerate(e['f'])])
 for ii in calls(len(order)):
  fill,kind,i=order[ii];nn=np.searchsorted(r['f'],fill,'right');ne=np.searchsorted(e['f'],fill,'right')
  a=r[:nn].copy();b=e[:ne].copy();cur=a if kind==0 else b;cur['t'][-1]=cur['dt'][-1]
  q.events(ev,m,a,b,ns[:nn],es[:ne],kind);nchecks+=14
 print('PASS bundle',m,'fields cumulative',nchecks,'seconds',round(time.perf_counter()-t,2),flush=True)
result=dict(fields=nchecks,stats=dict(q.STATS),scope='January captured source inputs exercised under original bundle 1–9 coefficient tables; not actual later-month account replay')
(D/'fixture_results.json').write_text(json.dumps(result,indent=2)+'\n');print(result,flush=True)
