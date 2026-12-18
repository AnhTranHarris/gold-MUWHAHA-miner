"""Measure warm-state event union on expanded captured source inputs.
This is a computational microbenchmark, not a trade-performance simulation."""
import os,sys,time,json
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
os.environ.pop('TL_ROUTE_PARITY',None)
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative';sys.path[:0]=[str(D.parent),str(W),str(D.parent.parent/'native_profit_baseline/wu02')]
import numpy as np
from policy_routes import direct as q
from v10_source import OriginalV10
from v11_event_source import OriginalEvents
m=9;v=OriginalV10(W/'original_v10');ev=OriginalEvents(W/'original_v11');f=np.load(W/'v10_fixture_capture.npz');z=np.load(W/'v11_event_fixture_capture.npz');r,e=z['r'],z['e'];p=f['parent'];V=v.static(m,r,p,f['X'],f['V9'],f['geo']);A=ev.static(m,e['reason'],z['eg']);ns=[];es=[]
for k in (0,1):
 b=np.where(p[:,2*k]>=0,p[:,2*k],p[:,2*k+1]>0);ns.append(np.column_stack((b,p[:,2*k],V[:,98+563*k+494:98+563*k+496])));es.append(A[:,71+30*k+10:71+30*k+16])
ns=np.ascontiguousarray(np.column_stack(ns),'f4');es=np.ascontiguousarray(np.column_stack(es),'f4')
# Duplicate only synthetic derived inputs for compute scaling, never tick data.
copies=12;period=int(max(r['t'][-1],e['t'][-1])-min(r['dt'][0],e['dt'][0])+60000);stride=max(r['f'][-1],e['f'][-1])+8
def expand(a):
 z=[]
 for k in range(copies):
  x=a.copy();x['f']+=stride*k;x['dt']+=period*k;x['t']+=period*k;z.append(x)
 out=np.empty(copies*len(a),dtype=a.dtype)
 for k,x in enumerate(z):out[k*len(a):(k+1)*len(a)]=x
 return out
r,e=expand(r),expand(e);ns=np.tile(ns,(copies,1));es=np.tile(es,(copies,1))
order=sorted([(int(f),0) for f in r['f']]+[(int(f),1) for f in e['f']])[-101:]
args=[]
for f,kind in order:
 n=np.searchsorted(r['f'],f,'right');ne=np.searchsorted(e['f'],f,'right');a=r[:n].copy();b=e[:ne].copy();cur=a if kind==0 else b;cur['t'][-1]=cur['dt'][-1]
 args.append((m,a,b,ns[:n],es[:ne],kind))
q.events(ev,*args[0]);q.ORIGINAL[3](ev,*args[0])
t=time.perf_counter();expected=[q.ORIGINAL[3](ev,*a) for a in args[1:]];old=time.perf_counter()-t
t=time.perf_counter();out=[q.events(ev,*a) for a in args[1:]];new=time.perf_counter()-t
np.testing.assert_array_equal(expected,out)
result=dict(callbacks=100,fields=1400,rows=len(r)+len(e),original_seconds=old,direct_seconds=new,speedup=old/new,scope='isolated warm-state V11 union on 12 repeated source fixtures under frozen September thresholds; not whole-engine throughput')
(D/'union_benchmark.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
