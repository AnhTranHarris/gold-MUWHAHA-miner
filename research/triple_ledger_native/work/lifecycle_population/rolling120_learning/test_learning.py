import sys,ctypes as C
from pathlib import Path
import numpy as np
from scipy.linalg import solve
from adaptive import Head
from runtime_learning import direct
D=Path(__file__).resolve().parent
ROOT=D.parent.parent/'runtime/triple_ledger_cumulative'
rng=np.random.default_rng(55)
# Same original objective, including intercept regularizer. Independently
# verify fixed-size sequential updates against a conventional batch solve.
for p,q,reg in [(239,2,220),(318,4,180),(161,1,200)]:
 x=rng.normal(size=(18,p));x[:,0]=1;y=rng.normal(size=(18,q))
 h=Head(p,q,reg)
 for i,(a,b) in enumerate(zip(x,y)):
  assert h.update(a,b,i)
  assert not h.update(a,b,i)
  if i<3:assert h.forecast(a) is None
  else:
   G=x[:i+1].T@x[:i+1]+np.diag([1.]+[reg]*(p-1))
   W=solve(G,x[:i+1].T@y[:i+1],assume_a='pos')
   np.testing.assert_allclose(h.forecast(x[:3]),x[:3]@W,rtol=1e-9,atol=1e-9)
 assert h.n==len(x)
print('PASS independent rank-one ridge, minimum support and de-duplication')
# Native book teacher parity including unknown child outcome and independent
# signed loss orientation. Rebuild exact pre-offer policy state once.
n=96;dt=np.cumsum(rng.integers(1000,15000,n)).astype('i8');t=dt+2
p=rng.integers(-1,2,n,dtype='i1');mask=rng.integers(1,256,(n,2),dtype='i4')
score=rng.normal(size=(n,7,2)).astype('f4');th=np.array([.2,.3],'f8')
cash=rng.integers(-900,901,(n,3,2),dtype='i4')
known=rng.integers(0,2,(n,3,2),dtype='u1');ready=np.broadcast_to(dt[:,None,None]+32001,(n,3,2)).copy()
core=C.CDLL(str(ROOT/'v16_stream_core.so'));core.v16_step.argtypes=[C.c_void_p,C.c_int64,C.c_int64,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_int,C.c_int];core.v16_step.restype=C.c_int
pre=np.full(3,-1,'i8');rows=[]
for i in range(n):
 r={'dt':dt[i],'t':t[i],'p':np.array([p[i],p[i]],'i1'),'mask':mask[i],'branch':np.stack([score[i],score[i]]),'pre':np.zeros((2,2,3),'i8'),'_teacher_cash':cash[i],'_teacher_known':known[i],'_teacher_ready':ready[i]}
 r['pre'][1,1]=pre;rows.append(r)
 core.v16_step(pre.ctypes.data,int(dt[i]),int(t[i]),int(p[i]),mask[i].ctypes.data,score[i].ctypes.data,th.ctypes.data,3,1,0)
lib=C.CDLL(str(ROOT/'r99_book_policy_counter.so'));fn=lib.r99_book_counter
fn.argtypes=[C.c_int]+[C.c_void_p]*9+[C.c_int,C.c_int64]+[C.c_void_p]*6;fn.restype=None
cut=int(dt[-1]+200000);tested=0
for b in range(3):
 a=[np.ascontiguousarray(v) for v in [dt,t,p,mask,score,th,cash[:,b],known[:,b],ready[:,b]]]
 out=np.empty((n,4),'f4');st=np.empty(n,'i4');chosen=np.empty(n,'i1');mature=np.empty(n,'i8');unknown=np.empty(n,'i4');compared=np.empty(n,'i4')
 fn(n,*[v.ctypes.data for v in a],b,cut,*[v.ctypes.data for v in [out,st,chosen,mature,unknown,compared]])
 for j in range(n):
  rr=[r for r in rows[j:] if r['dt']<=dt[j]+90000]
  ok,co,info=direct(rr,b,cut,th)
  assert ok==(mature[j]>=0)
  if ok:
   np.testing.assert_array_equal(co,out[j]);np.testing.assert_equal(info,[st[j],unknown[j],compared[j]]);tested+=1
  assert not direct(rr,b,int(dt[j]+125000),th)[0]
print('PASS exact native book teacher parity; mature comparisons',tested)
