"""Preserve complete V9 invalidation semantics, avoiding repeated column_stack.
Committed prefix and matured targets are stored in growable per-column banks.
Every prior element is still compared at the original arrival frontier.
"""
import ctypes as C
import numpy as np
import v9_exact
mem=C.CDLL(None).memcmp
mem.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t];mem.restype=C.c_int
class PrefixBank:
    def __init__(self):
        self.n=0;self.cap=0;self.buffers=[];self.nan=[]
    def same(self,arrays):
        if self.n==0:return True
        if len(arrays)!=len(self.buffers):return False
        for a,b,hasnan in zip(arrays,self.buffers,self.nan):
            a=a[:self.n];v=b[:self.n]
            if a.shape!=v.shape or a.dtype!=v.dtype or hasnan:return False
            if a.flags.c_contiguous and mem(a.ctypes.data,v.ctypes.data,v.nbytes)==0:continue
            if not np.array_equal(a,v):return False
        return True
    def extend(self,arrays,n):
        if self.buffers and n<self.n:
            # Original snapshot may contract. Retain the same logical prefix.
            self.n=n
            self.nan=[bool(np.isnan(b[:n]).any()) if b.dtype.kind in 'fc' else False for b in self.buffers]
        if not self.buffers or n>self.cap:
            cap=max(256,n,2*self.cap)
            banks=[np.empty((cap,)+a.shape[1:],dtype=a.dtype) for a in arrays]
            if self.buffers:
                for a,b in zip(banks,self.buffers):a[:self.n]=b[:self.n]
            else:self.nan=[False]*len(arrays)
            self.buffers=banks;self.cap=cap
        if n>self.n:
            for i,(a,b) in enumerate(zip(arrays,self.buffers)):
                b[self.n:n]=a[self.n:n]
                if b.dtype.kind in 'fc':self.nan[i]|=bool(np.isnan(b[self.n:n]).any())
        self.n=n
def columns(r,parent,static):
    a=tuple(r[k] for k in ('dt','t','f','sel','base_side','group','p'))+(parent,static)
    # Match numpy.column_stack's common dtype rather than comparing raw
    # integer and floating representations with different conversion rules.
    dtype=np.result_type(*[v.dtype for v in a])
    return tuple(np.asarray(v,dtype=dtype) for v in a)
def targets(r,paths):
    return (r['valid'],r['y'],paths)
def install():
    old=v9_exact.Stream
    class CompactStream(old):
        def __init__(self,m):
            super().__init__(m)
            self.columns=PrefixBank();self.targets=PrefixBank()
        def changed(self,r,parent,static,paths):
            if self.n>len(r)-1:return True
            if not self.n:return False
            return not (self.columns.same(columns(r,parent,static)) and self.targets.same(targets(r,paths)))
        def remember(self,r,parent,static,paths,n):
            k=int(np.searchsorted(r['t'][:n],int(r['dt'][n-1])-32000,side='right')) if n else 0
            self.columns.extend(columns(r,parent,static),n)
            self.targets.extend(targets(r,paths),k)
    v9_exact.Stream=CompactStream
