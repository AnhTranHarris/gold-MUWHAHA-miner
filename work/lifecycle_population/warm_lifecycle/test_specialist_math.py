"""Edge verification of certified cluster labels against the actual frozen model."""
import ctypes as C,json
from pathlib import Path
import numpy as np,joblib
from specialist_math import CLUSTER,ptr
root=Path(__file__).resolve().parents[2]/'runtime/triple_ledger_cumulative/original_v5'
o=joblib.load(root/'local_authority.joblib')['clusters'];c=np.ascontiguousarray(o.cluster_centers_)
assert c.dtype==np.float64 and c.shape==(32,105)
nf=c.shape[1];norm=np.ascontiguousarray((c*c).sum(1))
M=float(np.abs(c).max());bound=64*np.finfo('f8').eps*(nf+4)*nf*(M*M+10*M+25)
rng=np.random.default_rng(1201)
# Test actual centroids, interpolation, near bisectors and broad clipped inputs.
xs=np.vstack([np.clip(c,-5,5),np.clip((c[:-1]+c[1:])/2,-5,5),rng.uniform(-5,5,(256,nf)),rng.normal(size=(256,nf)).clip(-5,5)])
expected=o.predict(xs);count=0;fallback=0;minimum=float('inf')
for i,x in enumerate(xs):
 x=np.ascontiguousarray(x);margin=C.c_double()
 g=CLUSTER(ptr(x),ptr(c),ptr(norm),nf,len(c),bound,C.byref(margin))
 if g<0:fallback+=1;continue
 assert g==expected[i],(i,g,expected[i],margin.value)
 count+=1;minimum=min(minimum,margin.value)
# Exact tie, near tie, nonfinite and out-of-domain coordinates must fall back.
a=np.ascontiguousarray([[-1.,0.],[1.,0.]],dtype='f8');n=(a*a).sum(1)
for x in ([0.,0.],[1e-15,0.],[np.nan,0.],[6.,0.]):
 q=np.ascontiguousarray(x,dtype='f8');m=C.c_double()
 assert CLUSTER(ptr(q),ptr(a),ptr(n),2,2,1e-12,C.byref(m))==-1
print(json.dumps(dict(actual_model_fixture_rows=len(xs),certified=count,original_fallback=fallback,minimum_certified_margin=minimum,error_bound=bound,edge_fallbacks=4)))
