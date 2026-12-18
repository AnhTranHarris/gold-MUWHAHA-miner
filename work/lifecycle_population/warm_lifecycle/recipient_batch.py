"""Strict native batch verification of independent original recipient records."""
import ctypes as C
from collections import Counter
import numpy as np
STATS=Counter()
FAMILIES={'HFT':0,'PLERCI':1,'TRAIL':2,'WATCHDOG':3,'R03':4}
P=C.c_void_p;I=C.c_int;L=C.c_int64
def make(lib):
    fn=lib.hg_verify_recipient_batch
    fn.argtypes=[P]+[I]*6+[L,P,I,P];fn.restype=I
    return fn
def verify(fn,h,key,lane,cut,ident,family,rows):
    if not rows:return
    # Only addresses of immutable, referenced contiguous NumPy arrays.
    # This is a synchronous native call; no pointers persist in C++.
    a=np.asarray([(r.index,r.metadata.ctypes.data,r.values.ctypes.data) for r in rows],dtype='u8')
    v=fn(h,FAMILIES[family],*key,lane,cut,ident.ctypes.data,len(rows),a.ctypes.data)
    if v!=1:raise RuntimeError(('native recipient batch parity/maturity failure',family,key,lane,cut,v))
    STATS['batch_calls']+=1
    STATS['individual_receipts_checked']+=len(rows)
    STATS['original_native_checks']+=2*len(rows)
    STATS['ctypes_calls_avoided']+=2*len(rows)-1
