"""Native H06R4D one-event choice evaluator; original predictor and
multi-event fit remain untouched. Uses every horizon, role and threshold."""
import ctypes as C
from pathlib import Path
import os
import numpy as np
import h06r4d_event_connection as s
lib=C.CDLL(str(Path(__file__).with_name('surface_native.so')))
fn=lib.tl_h06r4d_choices
P=C.c_void_p
fn.argtypes=[P,P,C.c_float,C.c_int,C.c_int,P,P];fn.restype=C.c_int
original=s.choices
def choices(q,f,d,pred,gates):
    if d[0].shape[:2]!=(1,1) or d[0].dtype!=np.dtype('f4'):
        return original(q,f,d,pred,gates)
    off=int(d[1][0,0]);group=int(d[2][0,0]);out=np.full((len(s.NAMES),3),-1,'i1');out[:,0]=0;out[:,2]=0
    for mi,mode in enumerate(s.MODES):
        if mode not in pred:continue
        p,e=pred[mode]
        if p.shape!=(1,1,7,2,6) or e.shape!=(1,1,2) or p.dtype!=np.dtype('f4') or e.dtype!=np.dtype('f4'):
            return original(q,f,d,pred,gates)
        a=np.ascontiguousarray(p);b=np.ascontiguousarray(e)
        t=np.asarray([v for role in s.ROLES for v in (gates.get(mode+'_'+role,1e9),25)],'f8')
        if not np.isfinite(t).all() or not fn(a.ctypes.data,b.ctypes.data,float(d[0][0,0,1]),off,group,t.ctypes.data,out[10*mi:10*(mi+1)].ctypes.data):
            return original(q,f,d,pred,gates)
    if os.getenv('TL_SURFACE_PARITY')=='1':np.testing.assert_array_equal(out,original(q,f,d,pred,gates))
    return out
def install():
    s.choices=choices
