"""Fixed-size, causal rank-one ridge learning, not a trade history.
The Sherman-Morrison update is the single-observation form of the inherited
Woodbury residual equations. Independent domains never share target state.
"""
import numpy as np
from scipy.linalg.blas import dsyr,dsymv,dger
class Head:
    def __init__(self,p,q,reg):
        self.P=np.eye(p,dtype='f8',order='F')/reg;self.P[0,0]=1.
        self.W=np.zeros((p,q),'f8',order='F');self.n=0;self.last=-1
    def update(self,x,y,event):
        # Sources emit monotonic decision ids per head. No list of old ids.
        if event<=self.last:return False
        x=np.asarray(x,'f8');y=np.atleast_1d(np.asarray(y,'f8'))
        if not (np.isfinite(x).all() and np.isfinite(y).all()):raise ValueError('nonfinite teacher')
        v=dsymv(1.,self.P,x,lower=0);den=1.+x@v
        if not np.isfinite(den) or den<1.:raise ValueError('nonpositive ridge covariance')
        self.W=dger(1./den,v,y-x@self.W,a=self.W,overwrite_a=1)
        self.P=dsyr(-1./den,v,a=self.P,lower=0,overwrite_a=1)
        self.n+=1;self.last=int(event);return True
    def forecast(self,x,minimum=4):
        if self.n<minimum:return None
        return np.asarray(x,dtype='f8')@self.W
    @property
    def bytes(self):return self.P.nbytes+self.W.nbytes
class Bank:
    def __init__(self):self.heads={}
    def update(self,key,x,y,event,reg):
        if key not in self.heads:self.heads[key]=Head(len(x),np.size(y),reg)
        return self.heads[key].update(x,y,event)
    def predict(self,key,x,minimum=4):
        return self.heads[key].forecast(x,minimum) if key in self.heads else None
    def count(self,key):return self.heads[key].n if key in self.heads else 0
    def receipt(self):return {'heads':{'/'.join(map(str,k)):v.n for k,v in self.heads.items()},'coefficient_state_bytes':sum(h.bytes for h in self.heads.values())}
