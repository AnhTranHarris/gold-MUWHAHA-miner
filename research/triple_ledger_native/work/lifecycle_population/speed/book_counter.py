"""Native stateful R99 branch counter. Caches only closed 90s routing paths.
Each book's cash/maturity inputs are re-evaluated at every decision.
"""
from pathlib import Path
import ctypes as C
import numpy as np
import os
P=C.c_void_p;I=C.c_int
lib=C.CDLL(str(Path(__file__).with_name('book_counter_native.so')))
lib.tl_counter_new.argtypes=[];lib.tl_counter_new.restype=P
lib.tl_counter_free.argtypes=[P];lib.tl_counter_free.restype=None
lib.tl_counter.argtypes=[P,I]+[P]*9+[I,C.c_int64]+[P]*6;lib.tl_counter.restype=I
class Counter:
    def __init__(self):
        self.h=lib.tl_counter_new()
        if not self.h:raise MemoryError('native branch cache')
        self.last_cutoff=None
        self.last_n=0
    def __del__(self):
        if getattr(self,'h',None):lib.tl_counter_free(self.h)
    def __call__(self,dt,t,p,mask,score,th,cash,known,ready,book,cutoff):
        n=len(dt)
        # For non-chronological callers the original handles the domain.
        if self.last_cutoff is not None and (cutoff<self.last_cutoff or n<self.last_n):raise ValueError('nonchronological branch frontier')
        if n and dt[-1]>=cutoff:raise ValueError('unreceived row in branch cutoff')
        if self.last_cutoff is not None and n>self.last_n and dt[self.last_n]<self.last_cutoff:raise ValueError('late offer inside prior cutoff')
        a=[np.ascontiguousarray(x,d) for x,d in zip((dt,t,p,mask,score,th,cash,known,ready),('i8','i8','i1','i4','f4','f8','i4','u1','i8'))]
        expected=[(n,),(n,),(n,),(n,2),(n,7,2),(2,),(n,2),(n,2),(n,2)]
        if any(x.shape!=s for x,s in zip(a,expected)):raise ValueError('branch input shape')
        out=[np.empty((n,4),'f4'),np.empty(n,'i4'),np.empty(n,'i1'),np.empty(n,'i8'),np.empty(n,'i4'),np.empty(n,'i4')]
        if not lib.tl_counter(self.h,n,*[x.ctypes.data for x in a],book,cutoff,*[x.ctypes.data for x in out]):raise RuntimeError('native branch counter')
        self.last_cutoff=cutoff;self.last_n=n
        # Preserve original immutability.
        return tuple(np.frombuffer(x.tobytes(),x.dtype).reshape(x.shape) for x in out)
def install():
    from r99_book_connection import SourceMath
    old=SourceMath.counter
    def counter(self,dt,t,p,mask,score,th,cash,known,ready,book,cutoff):
        # Jan restored advisers use mode 1; other source callers could
        # interleave modes. Separate mode streams by source schedule input.
        # For mixed schedules, the C++ input identity check rebuilds safely.
        if not hasattr(self,'_tl_branch_cache'):self._tl_branch_cache={}
        cache=self._tl_branch_cache.setdefault(book,None)
        if cache is None:cache=Counter();self._tl_branch_cache[book]=cache
        args=(dt,t,p,mask,score,th,cash,known,ready,book,cutoff)
        # Live R99 source cutoff is an observed chronological prefix; do
        # not install globally for unrelated historical partial populations.
        try:out=cache(*args)
        except (ValueError,RuntimeError):
            self._tl_branch_cache.pop(book,None)
            return old(self,*args)
        if os.getenv('TL_BRANCH_PARITY')=='1':
            for x,y in zip(out,old(self,*args)):
                if x.tobytes()!=y.tobytes():raise RuntimeError('R99 branch counter parity failure')
        return out
    SourceMath.counter=counter
