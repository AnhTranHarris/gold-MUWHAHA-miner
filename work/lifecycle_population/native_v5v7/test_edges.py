"""Exact pointer alias and frozen membership transport tests; no market-performance claim."""
import os,sys,json
from pathlib import Path
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
os.environ['TL_V5V7_PARITY']='1'
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(D.parent),str(D.parent/'speed'),str(W)]
import numpy as np
from native_v5v7 import fast as F
from dispatch_exact import arr
from r132_native_connection import view
from v7_source import OriginalV7
F.native.configure(arr,view)
for dtype in ('f4','f8','i1','i2','i4','i8','u1','u2','u4','u8','>i4'):
    a=np.arange(20,dtype=dtype);p=int(a.ctypes.data)
    for native,old in ((F.native.arr,arr),(F.native.view,view)):
        v=native(p,dtype,len(a));r=old(p,dtype,len(a));F.check(v,r,'view parity')
        assert v.flags.c_contiguous==r.flags.c_contiguous and v.flags.aligned==r.flags.aligned and not v.flags.owndata
        v[0]=9;assert a[0]==9 and r[0]==9
        a[-1]=7;assert v[-1]==7
        v=native(p,dtype,0);r=old(p,dtype,0)
        F.check(v,r,'zero-length fallback')
# Misaligned native address must keep same alignment flags/bytes.
a=np.zeros(40,'u1');p=int(a.ctypes.data)+1
for native,old in ((F.native.arr,arr),(F.native.view,view)):
    v=native(p,'i4',3);r=old(p,'i4',3);assert v.flags.aligned==r.flags.aligned;F.check(v,r,'unaligned view')
    v[1]=126;assert r[1]==126
v=OriginalV7(W/'original_v7');mem=F.install_v7(v)
rng=np.random.default_rng(20261218)
for i in range(120):
    x=rng.normal(0,1 if i<60 else 100,(1,278)).astype('f4')
    mem(x,v.b['sc'],v.b['km'])
# Repeated exact centroid, distances and tie order.
for i in range(12):
    x=np.zeros((1,278),'f4');cols=v.members['cols'];x[:,cols]=v.b['sc'].inverse_transform(v.b['km'].cluster_centers_[i:i+1]);mem(x,v.b['sc'],v.b['km'])
r=F.receipt();r['scope']='Constructed pointer-alias/dtype/alignment/zero-length and V7 prototype membership fixtures';(D/'fixture.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r),flush=True)
