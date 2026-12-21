"""Causal prefix parity before window slides and mutation of immature labels.
Run in fresh process against predecessor and candidate archive.
"""
import ctypes as C
from pathlib import Path
import numpy as np, sys, tempfile, shutil
root,old,new=map(Path,sys.argv[1:])
sys.path.insert(0,str(new/'lineage/historical_independence'))
from finite_bridge import Finite
r0=np.load(root/'v9_fixture_capture.npz')['r']
rng=np.random.default_rng(123)
N=648
r=np.empty(N,dtype=r0.dtype);r[:]=r0[:N]
r['f']=np.arange(N)*5+1
r['dt']=1789967276000+np.arange(N)*340
r['t']=r['dt']+5
r['valid']=1
r['y']=rng.integers(-200,300,(N,2))
p9=rng.integers(-1,2,(N,2),dtype='i4')
p10=rng.random((N,4),dtype='f4');p10[:,::2]=p9
p11=rng.random((N,10),dtype='f4');p11[:,[0,4,5,9]]=rng.integers(-1,2,(N,4))
z9=rng.random((N,40))
z10=rng.random((N,244),dtype='f4');z10[:,[120,121,242,243]]=rng.integers(0,2,(N,4))
z11=rng.random((N,32),dtype='f4')
for m in (0,16):z11[:,m:m+5]=rng.integers(-1,2,(N,5));z11[:,m+3]=rng.integers(0,2,N);z11[:,m+11]=rng.integers(0,2,N)
paths=rng.integers(0,30001,(N,2,4),dtype='i4')
libs=[Finite(root,x/'candidate/finite_routes.so').lib for x in (old,new)]
temp=tempfile.TemporaryDirectory()
mutlib=Finite(root,Path(shutil.copy2(new/'candidate/finite_routes.so',Path(temp.name)/'mutated.so'))).lib
fresh=Finite(root,Path(shutil.copy2(new/'candidate/finite_routes.so',Path(temp.name)/'fresh.so'))).lib
def call(lib,v,k,a,b,c,x=None):
 f=getattr(lib,f'finite{v}');f.argtypes=[C.c_int,C.c_int]+[C.c_void_p]*(5 if v==9 else 4);f.restype=C.c_int
 out=np.empty({9:78,10:34,11:18}[v],'f8');args=[a,b[:k],c[:k]]+([x[:k]] if v==9 else [])
 assert f(9,k,*[z.ctypes.data for z in args],out.ctypes.data),v
 return out
matches={9:0,10:0,11:0}; diffs={9:0,10:0,11:0}; causal=0
for k in range(1,N+1):
 lo=int(np.searchsorted(r['dt'],r[k-1]['dt']-120000))
 a=np.empty(k-lo,dtype=r.dtype);a[:]=r[lo:k];bad=a['t']+32000>a[-1]['dt'];a['valid'][bad]=0;a[-1]['t']=a[-1]['dt']
 bmut=np.empty(len(a),dtype=r.dtype);bmut[:]=a;bmut['y'][bad]=123456
 for v,b,z,x in [(9,p9,z9,paths),(10,p10,z10,None),(11,p11,z11,None)]:
  bs=b[lo:k];zs=z[lo:k];xs=None if x is None else x[lo:k];xm=None if xs is None else xs.copy()
  if xm is not None:xm[bad]=123456
  n=call(libs[1],v,len(a),a,bs,zs,xs)
  m=call(mutlib,v,len(a),bmut,bs,zs,xm);np.testing.assert_array_equal(n,m);causal+=len(n)
  if lo==0:
   o=call(libs[0],v,k,a,bs,zs,xs)
   if v==9:ix=np.r_[30:39,69:78]; np.testing.assert_allclose(o[np.r_[0:30,39:69]],n[np.r_[0:30,39:69]],rtol=3e-6,atol=2e-6)
   else:ix=np.arange(len(o))
   matches[v]+=len(ix);diffs[v]+=int(np.count_nonzero(o[ix]!=n[ix]))
gap=np.empty(1,dtype=r.dtype);gap[:]=r[-1:];gap['f']+=20;gap['dt']+=3700000;gap['t']=gap['dt'];gap['valid']=0
for v,b,z,x in [(9,p9,z9,paths),(10,p10,z10,None),(11,p11,z11,None)]:
 args=(v,1,gap,b[-1:],z[-1:],None if x is None else x[-1:])
 np.testing.assert_array_equal(call(libs[1],*args),call(fresh,*args))
print('prefix policy coordinates',matches,'differences',diffs,'causal mutation coordinates',causal,'long-gap fresh-state parity 3/3')
assert sum(diffs.values())==0
