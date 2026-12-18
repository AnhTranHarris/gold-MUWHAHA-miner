"""Share only identical immutable source computations. Separate callbacks and decisions."""
from pathlib import Path
from collections import Counter
from contextlib import contextmanager
import ast,ctypes as C,threading,hashlib,os
import numpy as np
from hold_port import HoldPort,A
from protected_port import FastHoldPort
D=Path(__file__).resolve().parent
L=C.CDLL(str(D/'hft_tail.so'))
L.tl_hft01_tail.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p]
L.tl_hft01_tail.restype=C.c_int
STATS=Counter()
def tail_extract(q,f,s,labels=False):
    assert not labels and len(f)==len(s)==1 and q.flags.c_contiguous and f.dtype==np.dtype('i4') and s.dtype==np.dtype('i1')
    x=np.empty((1,96),'f4');o=np.empty(1,'i4')
    n=L.tl_hft01_tail(q.ctypes.data,len(q),f.ctypes.data,s.ctypes.data,x.ctypes.data,o.ctypes.data)
    STATS['tail_calls']+=1
    if not n:return {'x':x[:0],'o':o[:0]}
    assert n==1 and np.isfinite(x).all()
    STATS['feature_rows_avoided']+=int(o[0])-1
    return {'x':x,'o':o}
# Retain the complete original forecast method. Only replace the single-row
# extract operation (its consumer reads x[-1:] and o[-1], no earlier rows).
p=Path(HoldPort.forecast.__code__.co_filename)
node=next(n for c in ast.parse(p.read_text()).body if isinstance(c,ast.ClassDef) and c.name=='HoldPort' for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='forecast')
class Transform(ast.NodeTransformer):
    count=0
    def visit_Call(self,n):
        self.generic_visit(n)
        if ast.unparse(n.func)=='A.P.H.extract':
            self.count+=1;n.func=ast.Name(id='tail_extract',ctx=ast.Load())
        return n
tx=Transform();node=tx.visit(node);assert tx.count==1
env=dict(HoldPort.forecast.__globals__,tail_extract=tail_extract)
exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(p),'exec'),env)
tail_forecast=env['forecast']
# The HFT07 value head and persistence head call the exact same design(z,tc,2)
# within the same synchronous forecast. Keep both head matrix products and
# calibrations separate. Never cache adaptive weights or across different z.
_LOCK=threading.RLock()
@contextmanager
def shared_design():
    with _LOCK:
        original=A.design
        last=None
        def design(z,tc,kind):
            nonlocal last
            if last is not None and z is last[0] and tc is last[1] and kind==last[2]:
                STATS['design_reused']+=1
                return last[3]
            v=original(z,tc,kind)
            last=(z,tc,kind,v)
            STATS['design_calculated']+=1
            return v
        A.design=design
        try:yield
        finally:A.design=original
def frozen_equal(a,b):
    return a.keys()==b.keys() and all(a[k].dtype==b[k].dtype and a[k].shape==b[k].shape and a[k].tobytes()==b[k].tobytes() for k in a)
class SharedSource:
    def __init__(self):
        self.owner=None;self.j=-1;self.packets={}
    def register(self,owner):
        if self.owner is None:self.owner=owner
        else:
            assert owner.q is self.owner.q and owner.m==self.owner.m and owner.prefix is self.owner.prefix
            for name in ('mod','pm','m9'):
                assert frozen_equal(getattr(owner,name),getattr(self.owner,name)),name
    def forecast(self,owner,f,s,j,family):
        if j!=self.j:self.packets.clear();self.j=j
        key=(f,s,j,family)
        STATS['requests']+=1
        if key in self.packets:
            STATS['packet_reused']+=1
            # Maintain the owner-specific prefix required by its original
            # independent periodic reference comparison.
            if owner.last!=j:owner.pre=owner.prefix(owner.q[:j+1]);owner.last=j
            return self.packets[key]
        STATS['packet_calculated']+=1
        old=A.prefix;A.prefix=owner.prefix
        try:
            with shared_design():v=tail_forecast(owner,f,s,j,family)
        finally:A.prefix=old
        for a in v.values():
            if isinstance(a,np.ndarray):a.flags.writeable=False
        self.packets[key]=v
        return v
class SharedFastHoldPort(FastHoldPort):
    def __init__(self,*a,prefix,shared,**kw):
        super().__init__(*a,prefix=prefix,**kw);self.shared=shared;shared.register(self)
    def forecast(self,f,s,j,family):return self.shared.forecast(self,f,s,j,family)
