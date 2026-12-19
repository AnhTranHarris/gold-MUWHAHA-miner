"""Exact H06R4B/D geometry sharing. Independent coefficient banks and forecasts.
The holder lives only for one original SurfaceEvent.observe invocation.
Unqualified shapes, groups, coefficient types and nonfinite features fall back.
"""
from collections import Counter
import ctypes as C
from pathlib import Path
import numpy as np
from .state_reuse import pin,exact,H06R4B_PIN,H06R4A_BASIS_PIN
STATS=Counter()
lib=C.CDLL(str(Path(__file__).with_name('_observer_packet.so')))
f=lib.tl_observer_basis;f.argtypes=[C.c_void_p]*5;f.restype=C.c_int
D_PIN='346a07b10db834ac3e89d33fb1fd841e7011252550b16adcfa295988cd159d39'
F4=np.dtype('f4')
class Packet:
    def __init__(self):
        self.key=None;self.bases=None
    def get(self,x,which):
        key=x.tobytes()
        if key==self.key:
            STATS['geometry_reuses']+=1
            return self.bases[which]
        arrays=tuple(np.empty((1,n),'f4') for n in (45,157,30,72))
        contiguous=np.ascontiguousarray(x)
        if not f(contiguous.ctypes.data,*(v.ctypes.data for v in arrays)):
            return None
        for a in arrays:a.flags.writeable=False
        self.key=key;self.bases=arrays
        STATS['geometry_packets']+=1
        return arrays[which]

def valid(d,mode,modes):
    x,o,g,*_=d
    return (mode in modes and x.shape==(1,1,40) and x.dtype==F4
            and o.shape==(1,1) and g.shape==(1,1)
            and g.dtype.kind in 'iu' and 0<=int(g[0,0])<6)
def matches(a,shape):return type(a) is np.ndarray and a.shape==shape and a.dtype==F4

def predictors(oldb,oldd,holder,verify=False):
    def b(d,co,mode):
        if not valid(d,mode,('cost','reanchor')) or not matches(co,(6,45 if mode=='cost' else 157,31)):
            STATS['b_fallback']+=1;return oldb(d,co,mode)
        x,o,g,*_=d;z=holder().get(x,0 if mode=='cost' else 1)
        if z is None:STATS['b_fallback']+=1;return oldb(d,co,mode)
        # Same original NumPy product and normalization; no changed model math.
        p=(z@co[int(g[0,0])]).reshape(1,1,31)
        q=p[:,:,1:].reshape(1,1,6,5);probs=np.clip(q[:,:,:,:4],0,1)
        total=probs.sum(3,keepdims=True)
        probs=np.divide(probs,total,out=np.zeros_like(probs),where=total>0)
        out=(p[:,:,0],probs,q[:,:,:,4])
        STATS['b_predictions']+=1
        if verify:
            for a,v in zip(out,oldb(d,co,mode)):exact(a,v,'B packet');STATS['b_fields_exact']+=a.size
        return out
    def d(d,model,mode):
        if not valid(d,mode,('tick','structural')) or not isinstance(model,(tuple,list)) or len(model)!=2:
            STATS['d_fallback']+=1;return oldd(d,model,mode)
        width=30 if mode=='tick' else 72;co,early=model
        if not matches(co,(6,width,7,2,6)) or not matches(early,(6,width,2)):
            STATS['d_fallback']+=1;return oldd(d,model,mode)
        x,o,g,*_=d;z=holder().get(x,2 if mode=='tick' else 3)
        if z is None:STATS['d_fallback']+=1;return oldd(d,model,mode)
        k=int(g[0,0])
        p=(z@co[k].reshape(width,-1)).reshape(1,1,7,2,6)
        ep=(z@early[k]).reshape(1,1,2)
        for k in (1,2,3,5):p[...,k]=np.clip(p[...,k],0,1)
        p[...,4]=np.maximum(0,p[...,4])
        out=(p,ep)
        STATS['d_predictions']+=1;STATS['d_empty_groups_avoided']+=5
        if verify:
            for a,v in zip(out,oldd(d,model,mode)):exact(a,v,'D packet');STATS['d_fields_exact']+=a.size
        return out
    return b,d

def install(verify=False):
    import inspect
    from h06r4b_source import B
    from h06r4d_source import E
    from h06r4d_event_connection import SurfaceEvent
    oldb,oldd=B['predict'],E['predict']
    original=inspect.getclosurevars(oldb).nonlocals['original']
    pin(original,H06R4B_PIN);pin(original.__globals__['a'].basis,H06R4A_BASIS_PIN)
    pin(oldd,D_PIN)
    parent=SurfaceEvent.observe
    active=None
    def holder():
        if active is None:return Packet()
        return active
    b,d=predictors(oldb,oldd,holder,verify)
    def observe(self,*args):
        nonlocal active
        previous=active;active=Packet()
        try:return parent(self,*args)
        finally:active=previous
    B['predict'],E['predict'],SurfaceEvent.observe=b,d,observe
    return oldb,oldd,b,d
