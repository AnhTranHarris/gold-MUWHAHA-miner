"""Bounded, exact memoization of unchanged native matured fitting inputs.
No approximation, historical cache reuse across folds or discarded examples.
"""
from collections import OrderedDict
import numpy as np
from scipy.linalg import solve

class PriorCache:
    def __init__(self,max_bytes=32*1024*1024):
        self.max_bytes=max_bytes;self.bytes=0;self.items=OrderedDict();self.hits=0;self.misses=0
    def fit(self,key,fn,X,Y,reg=100,*,inverse=False):
        x=np.asarray(X);y=np.asarray(Y)
        size=x.nbytes+y.nbytes
        # Bounded storage for safe memory. Large inputs use original exact fit.
        if size>self.max_bytes//2:
            return fn(x,y,reg),self._inverse(x,reg) if inverse else None
        xb=x.tobytes();yb=y.tobytes();signature=(x.shape,x.dtype.str,y.shape,y.dtype.str,reg)
        row=self.items.pop(key,None)
        if row is not None:
            self.bytes-=row[0]
        if row is not None and row[1]==signature and row[2]==xb and row[3]==yb:
            self.hits+=1;w,inv=row[4:]
        else:
            self.misses+=1;w=fn(x,y,reg);inv=None
        if inverse and inv is None:inv=self._inverse(x,reg)
        size+=w.nbytes+(inv.nbytes if inv is not None else 0)
        if size<=self.max_bytes:
            while self.items and self.bytes+size>self.max_bytes:
                _,old=self.items.popitem(last=False);self.bytes-=old[0]
            self.items[key]=(size,signature,xb,yb,w,inv);self.bytes+=size
        return w,inv
    @staticmethod
    def _inverse(X,reg):
        G=(X.T@X).astype('f8');G.flat[::len(G)+1]+=reg;G[0,0]-=reg-1
        return solve(G,np.eye(len(G)),assume_a='pos')
