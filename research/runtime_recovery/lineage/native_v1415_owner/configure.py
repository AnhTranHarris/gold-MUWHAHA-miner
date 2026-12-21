"""Freeze native V14/V15 routing coefficients from the original loaded model families.
No callback or training executes here. Historical reference callbacks are used only by --check.
"""
import ctypes as C,os
import numpy as np
def install(ns,check):
    lib=C.CDLL(os.environ['TL_EVIDENCE_BINARY'])
    f=lib.tl_v1415_config
    f.argtypes=[C.c_int,C.c_int,C.c_int,C.c_void_p,C.c_void_p,C.c_int];f.restype=C.c_int
    for v in (14,15):
        obj=ns[f'v{v}']
        for (md,m),coef in sorted(obj.th.items()):
            th=np.ascontiguousarray(coef,'f8')
            assert th.shape==((8 if v==14 else 12),2)
            fb=np.ascontiguousarray(obj.fallback[md,m],'u1') if v==15 else None
            if fb is not None:assert fb.shape==(12,)
            if not f(v,m,md,th.ctypes.data,fb.ctypes.data if fb is not None else None,int(check)):
                raise RuntimeError('Native V14/V15 frozen calibration or authorization mismatch')
    print('NATIVE_V1415_CONFIG loaded 36 specialist mode/family banks; Python teacher audit='+str(bool(check)),flush=True)
    return lib
