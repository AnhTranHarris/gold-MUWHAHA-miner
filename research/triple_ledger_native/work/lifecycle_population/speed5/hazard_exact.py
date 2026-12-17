"""Opt-in candidate for H06R4B event-local policy calculation.
Original forecasts, memory table, gates, provider routes, full multi-row
policy/fit, and native order authority remain untouched."""
import ctypes as C
import os,sys
from pathlib import Path
import numpy as np
ROLES=('harvest','survive','runner','recover','joint')
MODES=('cost','reanchor')
GATE_NAMES=tuple(m+'_'+r+s for m in MODES for r in ROLES for s in (('','_memory') if m=='reanchor' else ('',)))
NAMES=tuple(n for name in GATE_NAMES for n in (name,'shadow_'+name))
INDEX={name:i for i,name in enumerate(NAMES)}
lib=C.CDLL(str(Path(__file__).with_name('hazard_native.so')))
P=C.c_void_p
fn=lib.tl_h06r4b_event
fn.argtypes=[C.c_float,C.c_int,C.c_int,C.c_int,C.c_float,P,P,P,P,P];fn.restype=C.c_int
def candidate(original):
    def choices(e,gates,mem):
        out=np.full((len(NAMES),2),-1,'i1');out[:,0]=0
        x=e['x'];off=int(e['event']-e['fill']);group=int(e['g'])
        if x.shape!=(40,) or x.dtype!=np.dtype('f4') or not 0<=group<6 or not 0<=off<2**31 or not np.isfinite(x[1]) or x[1]<0:
            return original(e,gates,mem)
        for mode,p in e['forecasts'].items():
            if mode not in MODES:return original(e,gates,mem)
            early,prob,delta=p
            if tuple(a.shape for a in p)!=((1,1),(1,1,6,4),(1,1,6)) or any(a.dtype!=np.dtype('f4') for a in p):
                return original(e,gates,mem)
            pp=np.ascontiguousarray(prob);dd=np.ascontiguousarray(delta)
            for use in ((False,True) if mode=='reanchor' else (False,)):
                keys=[mode+'_'+r+('_memory' if use else '') for r in ROLES]
                names=[n for key in keys for n in (key,'shadow_'+key)]
                thresholds=np.asarray([v for key in keys for v in (gates[key],25)],'f8')
                m=None
                if use and mem is not None:
                    if mem.shape!=(6,6,6) or mem.dtype!=np.dtype('f8'):return original(e,gates,mem)
                    k=int(np.float32(x[1]*np.float32(6)))
                    m=np.ascontiguousarray(mem[group,min(5,k)])
                z=np.empty((10,2),'i1')
                if not fn(float(x[1]),off,group,MODES.index(mode),float(early[0,0]),pp.ctypes.data,dd.ctypes.data,None if m is None else m.ctypes.data,thresholds.ctypes.data,z.ctypes.data):
                    return original(e,gates,mem)
                for i,n in enumerate(names):out[INDEX[n]]=z[i]
        out.setflags(write=False)
        if os.getenv('TL_HAZARD_PARITY')=='1':np.testing.assert_array_equal(out,original(e,gates,mem))
        return out
    return choices
def install():
    import h06r4b_policy_runtime as p
    original=p.choices
    if getattr(original,'_tl_hazard_native',False):return
    assert tuple(p.NAMES)==NAMES
    f=candidate(original);f._tl_hazard_native=True;p.choices=f
    # Existing native-fold import aliases must receive the same function
    # without replacing class objects, memory, state, model or other logic.
    for name in ('h06r4b_native_folds','h06r4b_probability_runtime'):
        m=sys.modules.get(name)
        if m is not None and getattr(m,'choices',None) is original:m.choices=f
