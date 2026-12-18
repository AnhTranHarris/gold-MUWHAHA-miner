"""Exact V17 independent frozen singleton head packet; no retained market data."""
from collections import Counter
from pathlib import Path
import ctypes as C
import os
import numpy as np
from .state_reuse import exact
STATS=Counter()
P=C.c_void_p
LIB=C.CDLL(str(Path(__file__).with_name('_v17_score_packet.so')))
SCORE=LIB.tl_v17_score_packet
SCORE.argtypes=[P,P,P,P,C.c_float,P];SCORE.restype=C.c_int
F4=np.dtype('f4')
VERIFY=os.getenv('TL_V17_SCORE_VERIFY')=='1'
def valid(a,shape):
    return type(a) is np.ndarray and a.shape==shape and a.dtype==F4 and a.flags.c_contiguous and a.flags.aligned
def reference(g,ac,vi,values,rt):
    # Source-order NumPy float32 arithmetic, including every state.
    o=np.empty(22,'f4')
    o[21]=(g[:,2]+.25*g[:,3]+.1*(vi-.5))[0]
    quality=g[:,1]+4*(g[:,0]-rt)+.35*g[:,5]+.25*(g[:,4]-.5)+.2*(vi-.5)+.25*(ac[:,0]-rt)
    o[:7]=quality[0]
    for st in range(7):
        v=values[st]
        o[7+st]=(v[:,0]+4*(v[:,1]-rt*v[:,2])-.15*v[:,3]+.15*(vi-.5)+.15*(ac[:,0]-rt))[0]
        o[14+st]=(v[:,0]+.35*(v[:,1]-rt*v[:,2])-.1*v[:,3])[0]
    return o
def native(g,ac,vi,values,rt):
    out=np.empty(22,'f4')
    if not SCORE(g.ctypes.data,ac.ctypes.data,vi.ctypes.data,values.ctypes.data,rt,out.ctypes.data):raise RuntimeError('V17 scoring ABI')
    return out
def packet(rows,G,g,ac,vi,rt):
    # Only the owned contiguous state geometry packet from WU05 qualifies.
    # Other shapes, dtypes, etc. use the exact original per-state path.
    if not (valid(rows,(7,1,269)) and valid(G,(269,4)) and valid(g,(1,6)) and valid(ac,(1,2)) and valid(vi,(1,)) and type(rt) is float):
        STATS['fallback']+=1;return None
    # 7 independently evaluated 1x269 @ 269x4 products, NOT 7x269 @ G.
    # Keep the singleton matrix multiply geometry; only batch dispatch.
    vals=rows@G
    if not valid(vals,(7,1,4)):
        STATS['fallback']+=1;return None
    out=native(g,ac,vi,vals,rt)
    if VERIFY:
        ref=np.stack([rows[i]@G for i in range(7)])
        exact(vals,ref,'V17 seven independent matrix products')
        exact(out,reference(g,ac,vi,ref,rt),'V17 native scores and correction')
        STATS['products_verified']+=7;STATS['score_fields_verified']+=22
    STATS['side_schedule_packets']+=1
    STATS['matrix_dispatches_avoided']+=6
    # Seven repeated regime-independent .15*offsets -> one each, and
    # the per-state v1-rate*v2 difference shared across its two outputs.
    STATS['invariant_multiplications_avoided']+=12
    STATS['state_product_and_difference_pairs_reused']+=7
    STATS['offset_subtractions_avoided']+=15
    return out
