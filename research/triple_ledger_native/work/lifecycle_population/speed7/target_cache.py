"""Cache deterministic original local target transform, never learning state.
Re-evaluate every changed row; if many disconnected changes, recompute whole
surface. Original V5 target equations remain the actual computation."""
import ctypes as C
from pathlib import Path
from collections import Counter
import os
import numpy as np

class TargetCache:
    def __init__(self,original):
        self.original=original;self.n=0;self.cap=0;self.y=None;self.result=None
        self.runs=np.empty((256,2),'i8');self.stats=Counter()
        lib=C.CDLL(str(Path(__file__).resolve().with_name('changed_rows.so')))
        self.detect=lib.tl_changed_runs
        self.detect.argtypes=(C.c_void_p,C.c_void_p,C.c_size_t,C.c_size_t,C.c_size_t,C.c_void_p,C.c_size_t)
        self.detect.restype=C.c_int64
    def __call__(self,y):
        # The original static one-row evaluations are cheap and must not
        # evict the long chronological target surface.
        if y.ndim!=3 or y.shape[1:]!=(2,5) or y.dtype!=np.int32 or len(y)<=1:
            return self.original(y)
        a=y if y.strides[1:]==(20,4) and y.strides[0]>=40 else np.ascontiguousarray(y)
        n=len(a);common=min(self.n,n)
        if n>self.cap:
            cap=max(n,256,self.cap*2)
            yy=np.empty((cap,2,5),'i4');r=np.empty((cap,4),'f8')
            if common:yy[:common]=self.y[:common];r[:common]=self.result[:common]
            self.y=yy;self.result=r;self.cap=cap
        count=self.detect(self.y.ctypes.data,a.ctypes.data,common,40,a.strides[0],self.runs.ctypes.data,len(self.runs))
        if count<0:ranges=[(0,n)]
        else:
            ranges=[(int(i),int(j)) for i,j in self.runs[:count]]
            if n>common:
                if ranges and ranges[-1][1]==common:ranges[-1]=(ranges[-1][0],n)
                else:ranges.append((common,n))
        for i,j in ranges:
            self.result[i:j]=self.original(a[i:j])
            self.y[i:j]=a[i:j]
            self.stats['computed_rows']+=j-i
        self.n=n;self.stats['calls']+=1;self.stats['original_rows']+=n
        # Callers consume this read-only view immediately; it is never returned
        # as a permanent record or made writable by the runtime.
        out=self.result[:n].view();out.flags.writeable=False
        if os.getenv('TL_SPEED7_PARITY')=='1':
            np.testing.assert_array_equal(out,self.original(y))
        return out
