"""Engineering-only deterministic kernel benchmark, NOT trading training.
Test original full prefix vs persistent speculative prefix at every row."""
import time,json,ctypes as C
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent;W=D.parent/'runtime/triple_ledger_cumulative'
P=C.c_void_p;I=C.c_int;F=C.c_double
from acceleration import lib
rng=np.random.default_rng(5517); n=6000
dt=np.cumsum(rng.integers(25,400,n,dtype='i8'));t=dt+rng.integers(1,50,n,dtype='i8')
g=rng.integers(0,263,(n,5),dtype='i4');base=rng.integers(0,2,n,dtype='i1');parent=np.where(rng.random(n)>.3,base,-1).astype('i1')
x=rng.random((n,8),dtype='f4');x[:,4]-=.5;valid=rng.integers(0,2,n,dtype='i4');y=rng.integers(-90,150,(n,2),dtype='i4');codes=rng.integers(0,256,(n,4),dtype='u2')
ptr=lambda x:x.ctypes.data
out=np.empty(n,'i1')
r10=C.CDLL(str(W/'v10_router.so')).route10;r10.argtypes=[I]+[P]*8+[F,I,P];r10.restype=I
r11=C.CDLL(str(W/'v11_router.so')).adaptive;r11.argtypes=[I]+[P]*11+[F,F,I,P];r11.restype=I
v11=np.ascontiguousarray(rng.random((n,8),dtype='f4'));v11[:,6]-=.5;score=np.ascontiguousarray(v11[:,:2]);win=np.ascontiguousarray(v11[:,2:4]);cash=np.ascontiguousarray(v11[:,4:6]);adv=np.ascontiguousarray(v11[:,6])
results={}
for name,kind,old,new in [
 ('V10_type5',10,lambda i:r10(i,*map(ptr,(dt,t,g,base,parent,x,y,valid)),.5,5,ptr(out)),lambda h,i:lib.route10_next(h,i,*map(ptr,(dt,t,g,base,parent,x,y,valid)),.5,5,8)),
 ('V11_adaptive',12,lambda i:r11(i,*map(ptr,(dt,t,base,parent,score,win,cash,adv,codes,y,valid)),.5,.1,0,ptr(out)),lambda h,i:lib.adaptive11_next(h,i,*map(ptr,(dt,t,base,parent,v11[:,0:],v11[:,2:],v11[:,4:],v11[:,6:],codes,y,valid)),.5,.1,0,8))]:
 a=np.empty(n,'i1');b=np.empty_like(a);st=time.perf_counter()
 for i in range(1,n+1):assert old(i)>=0;a[i-1]=out[i-1]
 old_s=time.perf_counter()-st;h=lib.route_create(kind);st=time.perf_counter()
 for i in range(1,n+1):b[i-1]=new(h,i)
 new_s=time.perf_counter()-st;lib.route_free(h,kind);np.testing.assert_array_equal(a,b)
 results[name]=dict(engineering_rows=n,identical=int((a==b).sum()),original_seconds=old_s,incremental_seconds=new_s,speedup=old_s/new_s)
 print(name,results[name],flush=True)
(D/'kernel_benchmark.json').write_text(json.dumps(results,indent=2)+'\n')
