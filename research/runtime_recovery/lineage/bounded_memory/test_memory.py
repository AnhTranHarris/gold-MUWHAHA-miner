"""Independent compact/native differential test, delayed teacher, absolute ordinals."""
import ctypes as C
from collections import Counter
import os, pathlib
import numpy as np
from memory import MemoryBridge,Window
P=C.c_void_p;I=C.c_int;L=C.c_int64
D=pathlib.Path(__file__).resolve().parent
R=pathlib.Path(os.environ['TL_INHERITED_RUNTIME'])
def bind(lib):
    for n,args,restype in [('new',[I],P),('free',[P],None),('step',[P,L,L,I,I,I,P,P,P,P,I],I),('mature',[P,I,I,I,I],I)]:
        f=getattr(lib,'v13_router_'+n);f.argtypes=args;f.restype=restype
    return lib
o=bind(C.CDLL(str(R/'v13_stream_router.so')));c=bind(C.CDLL(str(D/'v13_compact.so')))
c.v13_router_stat.argtypes=[P,I];c.v13_router_stat.restype=C.c_size_t
rng=np.random.default_rng(39191);modes=[]
for adapt in (0,1):
    a=o.v13_router_new(adapt);b=c.v13_router_new(adapt)
    pending=[];due=[];dt=0
    for i in range(1,20001):
        dt+=int(rng.integers(100,1400))
        while pending and pending[0][0]<=dt:
            _,f,valid,y0,y1=pending.pop(0)
            assert o.v13_router_mature(a,f,valid,y0,y1)==c.v13_router_mature(b,f,valid,y0,y1)==1
        t=dt+int(rng.integers(0,500))
        p=int(rng.integers(-1,2));mask=int(rng.integers(0,64));allow=int(rng.integers(1,4))
        sc=rng.normal(0,.3,2).astype('f4');w=rng.random(2).astype('f4');cash=rng.random(2).astype('f4');th=rng.normal(0,.3,2).astype('f8')
        args=(dt,t,i,p,mask,sc.ctypes.data,w.ctypes.data,cash.ctypes.data,th.ctypes.data,allow)
        assert o.v13_router_step(a,*args)==c.v13_router_step(b,*args)
        delay=int(rng.integers(31000,42000));y=rng.integers(-400,401,2);pending.append((t+delay,i,int(rng.integers(0,2)),int(y[0]),int(y[1])));pending.sort()
    for _,f,valid,y0,y1 in pending:assert o.v13_router_mature(a,f,valid,y0,y1)==c.v13_router_mature(b,f,valid,y0,y1)==1
    peak=c.v13_router_stat(b,1);retired=c.v13_router_stat(b,2)
    assert peak<100 and retired>19900
    modes.append(dict(adaptive=adapt,decisions=20000,peak=peak,retired=retired))
    o.v13_router_free(a);c.v13_router_free(b)
# No historical prefix fallback for an intentionally delayed observation.
class Fake:
    def __init__(self):
        self.rows={};self.cal={(0,9):{'R61_competing':np.array([[[0,.01],[0,.01]]],'f4')}}
    def fields(self,x,mode):return np.array([.25],'f4'),np.array([.6,.4],'f4'),None
    def streaming(self,*a):raise RuntimeError('forbidden prefix reconstruction')
    def policy(self,m,g,dt,t,d,f,x,p):
        row=dict(month=m,g=g,dt=dt,t=t,decision=d,x=x,parent=p,teacher=-1,label=None)
        row['out']=np.array([self.streaming(m,0,row,0)],'i4');self.rows[d]=row;return row['out']
    def teach(self,m,g,dt,t,d,teacher,x,p,o,y):
        r=self.rows[d];r['label']=y;r['teacher']=teacher;return y
v=Fake();b=MemoryBridge.__new__(MemoryBridge);b.check=False;b.memory=Counter();b.calls=Counter();b.fallback=Counter();b.streams={}
b.lib=C.CDLL(str(D.parent/'upstream_redesign/v12_stream_core.so'))
for n,args,ret in [('new',[],P),('free',[P],None),('observe',[P,L,I,I,P,P,I],None),('decide',[P,L,I,I,C.c_float,C.c_float],I)]:
    f=getattr(b.lib,'v12_stream_'+n);f.argtypes=args;f.restype=ret
b.bind_v12(v)
x=np.ones(1,'f4');p=np.array([0],'i4');y=np.array([1,10,-10],'i4')
v.policy(9,0,0,0,0,1,x,p)
v.policy(9,0,33000,33000,1,2,x,p)
assert b.memory['r62_late']==1 and b.calls['r62_mature']==0
v.teach(9,0,0,0,0,2,x,p,v.rows[0]['out'],y)
v.policy(9,0,34000,34000,2,3,x,p)
assert b.memory['r62_delayed_consumed']==1 and b.calls['r62_mature']==1 and 0 not in v.rows
v.policy(9,0,35000,35000,3,4,x,p)
assert b.calls['r62_mature']==1 and not b.fallback
for s in b.streams.values():b.lib.v12_stream_free(s[0])
w=Window()
for i in range(10000):w.append(i);w.retire(max(0,i-10));assert w[-1]==i
assert len(w)==10000 and w.base==9989 and len(w.data)<270
import json
print(json.dumps(dict(v13_native=modes,r62_late_teacher='consumed once after availability, no prefix replay',absolute_window='passed'),indent=2))
