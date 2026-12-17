import ctypes as C,time
from pathlib import Path
import numpy as np
from r62_state import Stream
W=Path(__file__).resolve().parents[2]/'runtime/triple_ledger_cumulative'
F=C.CDLL(str(W/'v12_router.so')).adapt;F.argtypes=[C.c_int]+[C.c_void_p]*10;F.restype=C.c_int
rng=np.random.default_rng(6262);n=20000
dt=np.cumsum(rng.integers(15,2400,n,dtype='i8'));t=dt+rng.integers(0,15,n,dtype='i8')
# Strictly chronological timestamps, including repeated times.
t=np.maximum.accumulate(t);p=rng.integers(0,2,n,dtype='i1');g=rng.integers(0,4,n,dtype='i4')
score=rng.normal(0,.06,n).astype('f4');prob=rng.random((n,2),dtype='f4');th=rng.normal(.02,.02,n).astype('f4')
y=rng.integers(-500,500,(n,2),dtype='i4');valid=rng.integers(0,2,n,dtype='i4')
# Test immediate, canonical, and deliberately late label releases.
release=np.searchsorted(dt,t+32000)+rng.integers(0,350,n);release=np.maximum(release,np.arange(n)+1)
order=np.argsort(release,kind='stable');Y=np.full((n,2),-100000,'i4');V=np.zeros(n,'i4');out=np.empty(n,'i1')
def run(new):
 Y.fill(-100000);V.fill(0);j=0;bank=Stream();result=[];clock=time.perf_counter()
 for i in range(n):
  while j<n and release[order[j]]<=i:
   k=int(order[j]);j+=1;Y[k]=y[k];V[k]=valid[k]
   if new:bank.teach(k,i,np.r_[valid[k],y[k]])
  if new:r=bank.add(i,int(dt[i]),int(t[i]),int(g[i]),int(p[i]),score[i],prob[i],th[i])
  else:
   a=[dt,t,p,g,score,prob,th,Y,V,out];assert F(i+1,*[x.ctypes.data for x in a])==i+1;r=out[i]
  result.append(r)
 return np.array(result),time.perf_counter()-clock
a,old=run(False);b,new=run(True);np.testing.assert_array_equal(a,b)
print(f"exact chronological decisions={n}, original C++ prefix={old:.3f}s, checkpointed C++={new:.3f}s, improvement={old/new:.2f}x")
