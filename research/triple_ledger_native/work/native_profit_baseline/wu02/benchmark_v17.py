from pathlib import Path
import ctypes as C,time,json,numpy as np
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative'
P=C.c_void_p;I=C.c_int;L=C.c_int64;ptr=lambda x:x.ctypes.data
orig=C.CDLL(str(W/'v17_step.so'));new=C.CDLL(str(D/'v17_branch.so'))
orig.branch.argtypes=[I]+[P]*9;orig.branch.restype=None
orig.v17_route_step.argtypes=[L,L,C.c_int8,P,P,I,I,P];orig.v17_route_step.restype=I
new.v17_target.argtypes=[I]+[P]*8;new.v17_target.restype=None
rng=np.random.default_rng(20261216);n=16000
dt=np.cumsum(rng.integers(100,1900,n,dtype='i8'));t=dt+rng.integers(0,2400,n,dtype='i8');p=rng.integers(-1,2,n,dtype='i1');sc=rng.normal(0,1,(n,7,2)).astype('f4');th=np.array([.8,.9],'f8');y=rng.integers(-150,220,(n,3),dtype='i4');y[:,0]=rng.integers(0,2,n)
pre=np.empty((n,3),'i8');slots=np.full(3,-1,'i8')
for i in range(n):
 pre[i]=slots;orig.v17_route_step(int(dt[i]),int(t[i]),int(p[i]),ptr(sc[i]),ptr(th),0,3,ptr(slots))
# Engineering comparison only. Each origin gets every candidate inside its 90s
# branch and an exact initial reservation state; no direction training.
ids=np.arange(1000,15000,40);ref=[];t0=time.perf_counter()
for i in ids:
 end=np.searchsorted(dt,dt[i]+125000,'right');o=np.empty((end,4),'f4');st=np.empty(end,'i4');s=np.empty(end,'i1')
 orig.branch(end,*map(ptr,(dt,t,p,sc,th,y,o,st,s)));ref.append([*o[i],st[i],s[i]])
a=time.perf_counter()-t0;got=[];t0=time.perf_counter()
for i in ids:
 end=np.searchsorted(dt,dt[i]+90000,'right');o=np.empty(6,'f8');new.v17_target(end-i,*map(ptr,(dt[i:end],t[i:end],p[i:end],sc[i:end],th,y[i:end],pre[i],o)));got.append(o)
b=time.perf_counter()-t0;np.testing.assert_array_equal(ref,got)
r=dict(targets=len(ids),original_s=a,incremental_target_s=b,speedup=a/b,scope='compiled teacher kernel only, synthetic deterministic engineering check')
(D/'v17_benchmark.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
