"""Required V12 activation for the ordinary cumulative historical engine.
Preserves V11->V12->V13 ordering, frozen calibration and all protected authority.
No source-state replay override, no training, no future-month calibration fallback.
"""
import ctypes as C
import traceback
import numpy as np
from r66_r68_connection import QT
from v12_stream_exact import IncrementalHistoricalV12
from v12_book_inputs import BookInputs,api,ptr
P=C.c_void_p;I=C.c_int;L=C.c_int64
STATIC=C.CFUNCTYPE(I,I,I,P,P,P)
POLICY=C.CFUNCTYPE(I,I,I,L,L,I,I,P,P,P)
TEACH=C.CFUNCTYPE(I,I,I,L,L,I,I,P,P,P,P,P)

def view(p,dtype,n):
    return np.frombuffer((C.c_char*(np.dtype(dtype).itemsize*n)).from_address(p),dtype,count=n)

class V12StreamingRuntime:
    def __init__(self,lib,h,q,month,source_tape):
        if not h or q.dtype!=QT or not q.flags.c_contiguous:raise ValueError('native V12 tape/handle')
        if hasattr(lib,'hg_aovl_v6_enable_source_state_replay'):raise ValueError('ordinary engine required')
        self.lib=lib;self.h=h;self.q=q;self.month=int(month);self.errors=[]
        self.source=IncrementalHistoricalV12(source_tape,month);self.source.verify_prefix(q)
        self.q.flags.writeable=False
        def static(m,g,dc,x,out):
            try:
                view(out,'f8',631)[:]=self.source.static(m,[g],view(dc,'f4',160),view(x,'f4',60))[0];return 1
            except Exception:self.errors.append(traceback.format_exc());return 0
        def policy(m,g,dt,t,d,f,x,p,out):
            try:
                view(out,'i4',28)[:]=self.source.policy(m,g,dt,t,d,f,view(x,'f8',631),view(p,'i4',14));return 1
            except Exception:self.errors.append(traceback.format_exc());return 0
        def teach(m,g,dt,t,d,teacher,x,p,o,y,out):
            try:
                view(out,'f8',46)[:]=self.source.teach(m,g,dt,t,d,teacher,view(x,'f8',631),view(p,'i4',14),view(o,'i4',28),view(y,'i4',15));return 1
            except Exception:self.errors.append(traceback.format_exc());return 0
        self.callbacks=(STATIC(static),POLICY(policy),TEACH(teach))
        if not api(lib,'hg_aovl_v12_bind',[P,STATIC,POLICY,TEACH])(h,*self.callbacks):raise RuntimeError('mandatory V12 bind failed; V11 union and zero received frontier required')
    def learners(self,trade_ids):
        if self.errors:raise RuntimeError(self.errors)
        return BookInputs(self.lib,self.h,self.q,self.source,trade_ids)
