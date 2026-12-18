"""Reuse previously developed H06R4D native exact single-event kernel.
Original predictors, each horizon, policy, gate, role, side and shadow retained.
Opt-in exhaustive comparison of native choices to the original Python event.
"""
import ctypes as C
from collections import Counter
from pathlib import Path
import os
import numpy as np
STATS=Counter()
def install():
    import h06r4d_event_connection as s
    original=s.choices
    fn=C.CDLL(str(Path(__file__).with_name('_surface_coop.so'))).tl_h06r4d_choices
    P=C.c_void_p
    fn.argtypes=[P,P,C.c_float,C.c_int,C.c_int,P,P];fn.restype=C.c_int
    parity=os.getenv('TL_SURFACE_VERIFY')=='1'
    def choices(q,f,d,pred,gates):
        def fallback():
            STATS['fallback_events']+=1
            return original(q,f,d,pred,gates)
        if d[0].shape[:2]!=(1,1) or d[0].dtype!=np.float32:return fallback()
        off=int(d[1][0,0]);group=int(d[2][0,0]);age=float(d[0][0,0,1])
        if not 0<=group<6 or not 0<=off<2**31 or not np.isfinite(age):return fallback()
        out=np.full((len(s.NAMES),3),-1,'i1');out[:,0]=0;out[:,2]=0
        eval_count=0
        for mi,mode in enumerate(s.MODES):
            if mode not in pred:continue
            p,e=pred[mode]
            if p.shape!=(1,1,7,2,6) or e.shape!=(1,1,2) or p.dtype!=np.float32 or e.dtype!=np.float32:return fallback()
            a=np.ascontiguousarray(p);b=np.ascontiguousarray(e)
            t=np.asarray([v for role in s.ROLES for v in (gates.get(mode+'_'+role,1e9),25)],'f8')
            if not np.isfinite(t).all() or not fn(a.ctypes.data,b.ctypes.data,age,off,group,t.ctypes.data,out[10*mi:10*(mi+1)].ctypes.data):return fallback()
            eval_count+=int((t<1e8).sum())*2
            STATS['mode_packets']+=1
        if parity:
            expected=original(q,f,d,pred,gates)
            if out.tobytes()!=expected.tobytes():
                raise AssertionError(('4D original policy parity',f,off,group,out.tolist(),expected.tolist()))
            STATS['original_events_compared']+=1
            STATS['original_policy_fields_compared']+=out.size
        STATS['native_events']+=1
        STATS['original_policy_calls_equivalently_processed']+=eval_count
        return out
    s.choices=choices
    return original,choices
