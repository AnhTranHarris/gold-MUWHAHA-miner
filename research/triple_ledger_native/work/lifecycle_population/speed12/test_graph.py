"""Standalone exact packet and geometry tests; run in a separate process."""
import ctypes as C
import numpy as np
import graph_exact as g
from pathlib import Path
import ast
P=C.c_void_p;I=C.c_int
F=C.CFUNCTYPE(I,I,I,P,P)
calls=0;rev=0;fail=False
@F
def oracle(m,r,x,o):
    global calls
    calls+=1
    if fail:return 0
    a=np.ctypeslib.as_array((C.c_float*60).from_address(x))
    b=np.ctypeslib.as_array((C.c_double*131).from_address(o))
    b[:]=float(a[0])+m+r+rev
    return 1
assert g.lib.tl_bind(9,C.cast(oracle,P),1)==1
cb=F(C.cast(g.lib.tl_ev,P).value)
a=np.zeros(60,'f4');b=np.empty(131,'f8')
def f(m=1,r=0):return cb(m,r,a.ctypes.data,b.ctypes.data)
assert f()==1 and b[0]==1
assert f()==1 and b[0]==1
a[0]=4;assert f()==1 and b[0]==5
assert f(3)==1 and b[0]==7
fail=True;assert f(5)==0;fail=False;assert f(5)==1 and b[0]==9
for i in range(6,150):assert f(i)==1
a[0]=0;assert f()==1
rev=1;assert f()==0
assert g.stats()['packets']['ev']['mismatch']==1
# Test actual original state feature mathematical function for all states,
# batches, signed zeros, arbitrary positive/negative finite input.
path=Path(__file__).resolve().parents[2]/'runtime/triple_ledger_cumulative/original_v16/research.py'
fn=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='statefeat')
scope={'np':np};exec(compile(ast.Module(body=[fn],type_ignores=[]),str(path),'exec'),scope)
old=scope['statefeat'];new=g.statefeat_wrapper(old);rng=np.random.default_rng(17)
for n in [1,2,11,129,1024]:
    B=rng.normal(size=(n,239)).astype('f4');B[:,1]=-0.;B[:,6]=0.
    for st in [*range(7),rng.integers(0,7,n,dtype='i4')]:
        assert old(B,st).tobytes()==new(B,st).tobytes()
print('packet cache: miss, exact hit, input/scalar change, failed oracle, eviction, changed-oracle detection; statefeat 40 bitwise batches')
from collections import Counter
from side_geometry import wrapper
stats=Counter();root=path.parents[1]
for k in (13,14,15):
    src=root/f'original_v{k}/research.py'
    names={'basis','form'} if k!=15 else {'features'}
    fns=[n for n in ast.parse(src.read_text()).body if isinstance(n,ast.FunctionDef) and n.name in names]
    scope={'np':np};exec(compile(ast.Module(body=fns,type_ignores=[]),str(src),'exec'),scope)
    old=scope['basis' if k!=15 else 'features'];fast=wrapper(old,k,True,stats)
    for j in range(256):
        x=rng.normal(0,10,(1,52 if k==13 else 72)).astype('f4');x[0,j%x.shape[1]]=-0.;mask=np.array([j-128],'i4')
        for s in (0,1):
            if k!=15:fast(x,mask,s)
            else:
                z=rng.normal(0,10,(1,84)).astype('f4');z[0,j%84]=-0.;a=dict(pop=np.array([j%4],'i4'),mask=mask,pad=np.array([255-j],'i4'));fast(x,z,a,np.array([0]),s)
print('Side geometry exact checks:',dict(stats))
