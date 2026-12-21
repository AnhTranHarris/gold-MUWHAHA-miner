"""Numerical native parity and paired microbenchmark on prior-only geometry."""
import ctypes as C,sys,json,time,hashlib
from pathlib import Path
import numpy as np
from compact_runtime import CompactAnalog,ref,sha,ORDER,adv
D=Path(__file__).resolve().parent;R=Path(sys.argv[1]).resolve()/'original_v11';prior=Path(sys.argv[2]).resolve();out=Path(sys.argv[3]).resolve()
with np.load(prior) as z:q=np.ascontiguousarray(z['m8'],'f4')
model=CompactAnalog(R);w=[];reference=[]
for m in (0,1):
 with np.load(D/f'analog_mode{m}_family9.npz') as z:w.append(dict(z))
 with np.load(R/f'model_{m}_9.npz') as z:reference.append(tuple(z[k] for k in ('analog_x','analog_y','analog_norm','analog_temp')))
def np_pred(q,w):
 a=np.tanh(q@w['a'].T+w['ab']);b=np.tanh(a@w['b'].T+w['bb']);p=b@w['o'].T+q@w['s'].T+w['ob']
 ix=[0,1,4,5,6,8,9,11,12,13];p[:,ix]=np.clip(p[:,ix],0,1)
 for x,y in [(4,0),(5,1),(8,6),(11,9)]:p[:,x]=np.minimum(p[:,x],p[:,y])
 p[:,12:14]/=np.maximum(1e-7,p[:,12:14].sum(1))[:,None];return p
def native(q):
 r=np.empty((len(q),2,14),'f4');assert model.fn(q.ctypes.data,len(q),model.w[0].ctypes.data,model.w[1].ctypes.data,r.ctypes.data);return r
p=native(q);maxerr=[]
for m in (0,1):
 err=np.max(np.abs(p[:,m,:]-np_pred(q,w[m])));maxerr.append(float(err));assert err<2e-5
# Reject malformed and nonfinite inputs before reading any samples.
bad=q[:1].copy();bad[0,0]=np.nan;r=np.zeros((1,2,14),'f4')
assert model.fn(bad.ctypes.data,1,model.w[0].ctypes.data,model.w[1].ctypes.data,r.ctypes.data)==0
assert model.fn(q.ctypes.data,0,model.w[0].ctypes.data,model.w[1].ctypes.data,r.ctypes.data)==0
try:model.predict_pair(q[:1],8)
except RuntimeError:pass
else:raise AssertionError('unauthorized family accepted')
# Scalar connected-style queries, same q, independent banks; alternated A/B.
# Original optimized parent uses one common q-norm, separate dot/weight/normalize.
lib=C.CDLL(str(D.parent/'source_heads/packet.so'));norm=lib.v11_analog_normalize;norm.argtypes=[C.c_void_p];norm.restype=C.c_int
def original_pair(x):
 qnorm=(x*x).sum(1)[:,None];res=[]
 for b,y,d,temp in reference:
  z=np.maximum(0,qnorm+d[None,:]-2*x@b.T);weights=np.exp(-np.minimum(80,(z-z.min(1)[:,None])/temp)).astype('f4');v=weights@y
  assert norm(v.ctypes.data);res.append((v[:,:6],v[:,6:12][:,[0,3,1,4,2,5]],v[:,12:14]))
 return res
def comp_pair(x):return model.predict_pair(x,9)
x=q[:3272];t={}
for f in (original_pair,comp_pair):
 for a in x[:128]:f(a[None,:])
for name,f in [('old_1',original_pair),('new_1',comp_pair),('new_2',comp_pair),('old_2',original_pair)]:
 start=time.perf_counter()
 for a in x:f(a[None,:])
 t[name]=time.perf_counter()-start
old=(t['old_1']+t['old_2'])/2;new=(t['new_1']+t['new_2'])/2
rec=dict(geometry_queries=len(q),native_numpy_max_abs=maxerr,nonfinite_rejected=True,unauthorized_family_rejected=True,pair_queries_per_timed_run=len(x),timings_seconds=t,mean_original_seconds=old,mean_compact_seconds=new,speedup=old/new,model_coefficient_bytes=model.max_model_bytes,raw_bank_bytes=sum(sum(v.nbytes for v in r) for r in reference),qualification='isolated scalar parent vs compact pair inference; not connected replay QPS')
out.write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec,indent=2))
