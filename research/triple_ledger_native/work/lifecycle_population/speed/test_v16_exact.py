from pathlib import Path
import numpy as np,ctypes as C,time,json
from v16_exact import row
ROOT=Path(__file__).resolve().parents[2]/'runtime/triple_ledger_cumulative'
P=C.c_void_p;I=C.c_int
lib=C.CDLL(str(ROOT/'v16_competition.so'))
lib.counter.argtypes=[I]+[P]*6;lib.counter.restype=None
lib.policy_counter.argtypes=[I]+[P]*10;lib.policy_counter.restype=None
ptr=lambda a:a.ctypes.data
rng=np.random.default_rng(57);n=22000
dt=np.cumsum(rng.integers(70,2500,size=n,dtype='i8'));t=dt+rng.integers(0,3500,size=n,dtype='i8');p=rng.integers(-1,2,size=n,dtype='i1');mask=rng.integers(0,2,size=(n,2),dtype='i4');score=rng.normal(size=(n,7,2)).astype('f4');y=rng.integers(-1000,1000,size=(n,5),dtype='i4');y[:,0]=rng.integers(0,2,size=n,dtype='i4')
checks=0;ref_s=fast_s=0
for th in (np.array([.2,.5]),np.array([np.inf,np.inf]),np.array([-.2,.3])):
    for stop in (256,2048,10000,n):
        a=np.empty((stop,4),'f4');s=np.empty(stop,'i4');b=np.empty_like(a);z=np.empty_like(s);c=np.empty(stop,'i1')
        for j in rng.integers(0,stop,size=40):
            start=time.perf_counter()
            lib.counter(stop,*map(ptr,(dt,t,p,y,a,s)))
            lib.policy_counter(stop,*map(ptr,(dt,t,p,mask,score,th,y,b,z,c)))
            ref=np.column_stack([a,s,b,z,c])[j]
            ref_s+=time.perf_counter()-start
            start=time.perf_counter();v=row(dt[:stop],t[:stop],p[:stop],mask[:stop],score[:stop],th,y[:stop],int(j));fast_s+=time.perf_counter()-start
            assert v.tobytes()==ref.tobytes(),(stop,j,v,ref);checks+=1
print(json.dumps(dict(checks=checks,all_bitwise_equal=True,original_seconds=ref_s,optimized_seconds=fast_s,speedup=ref_s/fast_s),indent=2))
