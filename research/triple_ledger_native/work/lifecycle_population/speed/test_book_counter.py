"""Differential test against the original compiled native book counter."""
import ctypes as C,json,time
from pathlib import Path
import numpy as np
from book_counter import Counter
P=C.c_void_p;I=C.c_int
orig=C.CDLL(str(Path(__file__).resolve().parents[2]/'runtime/triple_ledger_cumulative/r99_book_policy_counter.so'))
f=orig.r99_book_counter;f.argtypes=[I]+[P]*9+[I,C.c_int64]+[P]*6;f.restype=None
def reference(*args):
    dt,t,p,mask,score,th,cash,known,ready,book,cutoff=args;n=len(dt)
    out=[np.empty((n,4),'f4'),np.empty(n,'i4'),np.empty(n,'i1'),np.empty(n,'i8'),np.empty(n,'i4'),np.empty(n,'i4')]
    f(n,*[np.ascontiguousarray(a).ctypes.data for a in args[:9]],book,cutoff,*[a.ctypes.data for a in out])
    return out
rng=np.random.default_rng(55);n=14000
dt=np.cumsum(rng.integers(300,1800,size=n,dtype='i8'));t=dt+rng.integers(0,3500,size=n,dtype='i8')
p=rng.choice(np.array([-1,0,1],dtype='i1'),size=n,p=[.5,.25,.25]);mask=rng.integers(0,2,size=(n,2),dtype='i4');score=rng.normal(size=(n,7,2)).astype('f4');th=np.array([.15,.25],'f8');cash=rng.integers(-600,600,size=(n,2),dtype='i4');ready=dt[:,None]+rng.integers(20000,160000,size=(n,2),dtype='i8');known=rng.integers(0,2,size=(n,2),dtype='u1')
rtime=ntime=0.;checks=0
for book in range(3):
    opt=Counter()
    for stop in range(30,n,173):
        cut=int(dt[stop])
        a=(dt[:stop],t[:stop],p[:stop],mask[:stop],score[:stop],th,cash[:stop],known[:stop],ready[:stop],book,cut)
        start=time.perf_counter();x=reference(*a);rtime+=time.perf_counter()-start
        start=time.perf_counter();y=opt(*a);ntime+=time.perf_counter()-start
        for lhs,rhs in zip(x,y):assert lhs.tobytes()==rhs.tobytes(),(book,stop)
        checks+=1
print(json.dumps(dict(checks=checks,all_bitwise_equal=True,original_seconds=rtime,optimized_seconds=ntime,speedup=rtime/ntime),indent=2))
