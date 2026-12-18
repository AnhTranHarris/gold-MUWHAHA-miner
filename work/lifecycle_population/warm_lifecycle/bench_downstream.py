import ctypes as C, pathlib,time,json
import numpy as np
import downstream_exact as X
D=pathlib.Path(__file__).resolve().parent;W=D.parents[1]
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
ca=C.CDLL(str(W/'runtime/triple_ledger_cumulative/original_plerci/plerci_capital/cadence.so'))
ca.cadence.argtypes=[C.c_void_p]*3+[C.c_int,C.c_void_p]
rng=np.random.default_rng(20261218)
z={}
for m in (2,3,8):
 # Copy precisely one short engineering window into RAM for fair microtiming.
 q=np.array(np.memmap(W/'runtime/tl_range05_scratch/raw'/f'month{m:02}.bin',dtype=Q,mode='r')[:30000])
 idx=rng.integers(0,len(q),5000,dtype='i4')
 a=np.empty((2,38),'f4');b=np.empty_like(a);s=np.array([0,1],'i1');i=np.zeros(2,'i4')
 def run(stage):
  t=time.perf_counter()
  for j in idx:
   if stage=='A':
    i[:]=j;ca.cadence(q.ctypes.data,i.ctypes.data,s.ctypes.data,2,a.ctypes.data)
   else:assert X.lib.tl_cadence_pair(q.ctypes.data,int(j),b.ctypes.data)
  return time.perf_counter()-t
 run('A');run('B')
 t=[(x,run(x)) for x in 'ABBA']
 z[m]=dict(calls=5000,seconds=t,speedup=sum(v for k,v in t if k=='A')/sum(v for k,v in t if k=='B'))
 print(m,z[m],flush=True)
(D/'cadence_benchmark.json').write_text(json.dumps(z,indent=2))
