import sys,time,json,ctypes as C, pathlib
import numpy as np
D=pathlib.Path(__file__).resolve().parent
W=D.parents[1]
sys.path[:0]=[str(W/'runtime/triple_ledger_cumulative'),str(W/'hold_wu03'),str(W/'hold_wu01')]
import downstream_exact as X
from types import SimpleNamespace
from protected_port import Prefix
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
ca=C.CDLL(str(W/'runtime/triple_ledger_cumulative/original_plerci/plerci_capital/cadence.so'))
ca.cadence.argtypes=[C.c_void_p]*3+[C.c_int,C.c_void_p]
rng=np.random.default_rng(20261218)
result={}
for month in (2,3,8):
 q=np.memmap(W/'runtime/tl_range05_scratch/raw'/f'month{month:02}.bin',dtype=Q,mode='r')
 idx=np.r_[np.arange(16),rng.integers(16,len(q),1500)]
 a=np.empty((2,38),'f4');b=np.empty_like(a);s=np.array([0,1],'i1');i=np.zeros(2,'i4')
 p=SimpleNamespace(q=q);old=0;new=0
 for j in idx:
  i[:]=j;t=time.perf_counter();ca.cadence(q.ctypes.data,i.ctypes.data,s.ctypes.data,2,a.ctypes.data);old+=time.perf_counter()-t
  t=time.perf_counter();assert X.lib.tl_cadence_pair(q.ctypes.data,int(j),b.ctypes.data);new+=time.perf_counter()-t
  X.checked(a,b)
 q=q[:30000];ref=Prefix(len(q));got=Prefix(len(q))
 old_prefix=new_prefix=0;front=1;calls=0
 while front<len(q):
  front=min(len(q),front+int(rng.integers(1,30)))
  t=time.perf_counter();r=ref(q[:front]);old_prefix+=time.perf_counter()-t
  t=time.perf_counter();z=X.prefix(got,q[:front]);new_prefix+=time.perf_counter()-t
  for x,y in zip(r,z):X.checked(x,y)
  calls+=1
 result[str(month)]=dict(cadence_samples=len(idx),cadence_ref_seconds=old,cadence_new_seconds=new,prefix_calls=calls,prefix_ticks=len(q),prefix_ref_seconds=old_prefix,prefix_new_seconds=new_prefix)
 print(month,result[str(month)],flush=True)
(D/'downstream_fixture.json').write_text(json.dumps(result,indent=2))
