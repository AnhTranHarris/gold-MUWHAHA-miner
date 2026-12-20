"""Share R5A/B immutable feature coordinates; keep every frozen specialist head.
Uses the archived feature names/coefficients as the authoritative output layout.
No training, changes in thresholds, or suppression of opportunities.
"""
import numpy as np
import ctypes as C
import os
from pathlib import Path

def native_path(lib,q,d):
    if q.dtype.itemsize!=16 or not q.flags.c_contiguous:raise ValueError("R5 quote ABI")
    out=np.empty((2,5),"f4")
    if not lib(q.ctypes.data,len(q),int(d),out.ctypes.data):raise RuntimeError("R5 native path")
    return out

def basis_both_widths(x,q,f,side,path=None):
    # All original equations retain their archived order of FP operations.
    x=np.asarray(x,dtype='f4')
    n=len(x); s=1 if side==0 else -1
    z=x[:,:192].reshape(n,12,16)
    sp=np.maximum(1,x[:,225]); spread=sp[:,None]
    up=np.expm1(np.minimum(z[:,:,2]+0,25))+np.expm1(np.minimum(z[:,:,4],25))
    dn=np.expm1(np.minimum(z[:,:,3],25))+np.expm1(np.minimum(z[:,:,5],25))
    scale=np.sqrt(up+dn)+spread+2
    re=-s*(z[:,:,0]+z[:,:,1])/scale
    eff=-s*(z[:,:,6]+z[:,:,7])/2
    pos=(1-(z[:,:,8]+z[:,:,9])/2) if side==0 else (z[:,:,8]+z[:,:,9])/2
    vol=np.log1p(np.sqrt(up+dn)/(spread+2))
    asym=s*(up-dn)/(up+dn+1)
    names=['constant']; pieces=[np.ones((n,1),'f4')]
    def put(keys,val):
        names.extend(keys)
        pieces.append(np.asarray(np.clip(val,-6,6),dtype='f4').reshape(n,len(keys)))
    # Window-major ordering preserved exactly.
    kinds=('pullback','efficiency','extreme','semivariance','pressure','activity','pullback_near_extreme','recovery_contrast')
    put([f'{k}_{i}' for i in range(12) for k in kinds],np.stack((re,eff,pos,asym,s*z[:,:,12],vol,np.maximum(re,0)*pos,re*asym),axis=2))
    pairs=[(0,2),(1,4),(2,6),(4,7),(6,9),(8,11)]
    a,b=np.array(pairs).T; curv=re[:,b]-re[:,a]
    kinds=('reversal_curvature','compression','countertrend','activity_change')
    put([f'{k}_{i}_{j}' for i,j in pairs for k in kinds],np.stack((curv,curv*pos[:,b],re[:,a]*re[:,b],vol[:,a]-vol[:,b]),axis=2))
    for k in range(4):
        j=192+5*k
        put([f'intrinsic_{t}_{k}' for t in ('trend','pivot','extreme','age')],np.column_stack((s*x[:,j],s*x[:,j+1]/(sp+20*(2**k)),s*x[:,j+2]/(sp+20*(2**k)),x[:,j+3]/10)))
    put(['spread','hour_sin','hour_cos','last_quote_age'],np.column_stack((np.log1p(sp)/4,x[:,223],x[:,224],x[:,226]/8)))
    d=np.asarray(f,dtype='i4')-1
    bid=q['b']; ask=q['a']; mid=(bid[d].astype('f4')+ask[d])/2; cursp=ask[d]-bid[d]
    # Vectorize only independent lag positions; no reordering of path sums.
    lags=np.array([1,2,4,8,16,32,64]); i=np.maximum(d[:,None]-lags,0)
    old=(bid[i].astype('f4')+ask[i])/2
    den=spread+np.sqrt(lags)*4
    u=s*(mid[:,None]-old)/den
    put([f'{t}_{lag}' for lag in lags for t in ('event_return','event_spread_change','event_recovery')],
        np.stack((u,(cursp[:,None]-(ask[i]-bid[i]))/(spread+2),u*re[:,2,None]),axis=2))
    lags=np.array([4,16,64]); prev=np.maximum(d[:,None]-lags,0); half=np.maximum(d[:,None]-lags//2,0)
    p=(bid[prev].astype('f4')+ask[prev])/2; h=(bid[half].astype('f4')+ask[half])/2
    acc=s*(mid[:,None]-2*h+p)/(spread+np.sqrt(lags)*4)
    put([f'{t}_{lag}' for lag in lags for t in ('event_curvature','event_reversal')],np.stack((acc,np.maximum(acc,0)*np.maximum(re[:,2,None],0)),axis=2))
    # Ordered path accumulation, unchanged sequential float32 rounding.
    for w in (8,32):
        if path is not None:
            z=path[int(w==32)]
            area,B,A,turn=(np.array([z[k]],'f4') for k in (0,1,2,3+side))
        else:
            B=np.zeros(n,'f4'); A=B.copy(); area=B.copy(); turn=B.copy(); last=B.copy()
            for k in range(w,0,-1):
                p=np.maximum(d-k,0); i=np.maximum(d-k+1,0)
                db=bid[i]-bid[p]; da=ask[i]-ask[p]
                area+=B*da-A*db; B+=db; A+=da
                step=s*(db+da); turn+=(step>0)&(last<0); last=np.where(step!=0,step,last)
        put([f'ordered_area_{w}',f'rejection_turns_{w}',f'ordered_quote_return_{w}'],np.column_stack((s*area/(sp+4*np.sqrt(w))**2,turn/w,s*(B+A)/(sp+4*np.sqrt(w)))))
    for k in range(2):
        j=213+5*k
        put([f'mature_peak_{k}',f'mature_win_{k}',f'mature_exclusive_{k}'],
            np.column_stack((np.arcsinh(x[:,j]/100),x[:,j+1],x[:,j+4])))
    return np.ascontiguousarray(np.concatenate(pieces,axis=1)),names

class SharedR5:
    """One event-local calculation for both width families; no cross-event caching."""
    def __init__(self,original,fast=False,native=False):
        self.original=original;self.fast=fast;self.path_kernel=None
        if native:
            self.lib=C.CDLL(os.environ.get("TL_EVIDENCE_LIB",str(Path(__file__).with_name("density.so")))); self.path_kernel=self.lib.r5_path_pair
            self.path_kernel.argtypes=[C.c_void_p,C.c_int,C.c_int,C.c_void_p];self.path_kernel.restype=C.c_int
        self.calls=0;self.shared=0;self._ix=None
    def pair(self,x,q,f):
        o=self.original; n=len(x); r=np.empty(n,dtype=[('x','<f4',(228,)),('f','<i4')]);r['x']=x[:,:228];r['f']=f
        bases=[]
        path=native_path(self.path_kernel,q,f[0]-1) if self.path_kernel is not None and n==1 else None
        for side in (0,1):
            z,names=basis_both_widths(x,q,f,side,path) if self.fast else o.basis(r,q,side,True)
            if self._ix is None:
                assert np.array_equal(o.coeff[True]['names'],names)
                self._ix=np.array([names.index(k) for k in o.coeff[False]['names']])
            else:
                assert len(names)==180
            bases.append((np.ascontiguousarray(z[:,self._ix]),z))
        outs=[]
        for ext in (False,True):
            c=o.coeff[ext]; z={};terms=[];heads=[];modes=[]
            for s in (0,1):
                X=bases[s][int(ext)];terms.append(X)
                for typ in ('ledger','imitation','native','economic'):
                    v=X@c[f'{typ}_{s}'];z[f'{ext}_{typ}_{s}']=v;heads.append(v)
                modes.append(np.column_stack([o.head(z,ext,s,m) for m in ('ledger','imitation','hybrid','native','economic','transfer')]))
            if ext:
                out=np.column_stack((*terms,*heads,*modes,*[modes[1][:,i]>modes[0][:,i] for i in (0,1,3)]))
            else:
                m=('ledger','imitation','hybrid','native','economic','transfer')
                chosen=o.selection['chosen']['False'];sc0=modes[0][:,m.index(chosen['buy'])];sc1=modes[1][:,m.index(chosen['sell'])]
                out=np.column_stack((*terms,*heads,*modes,modes[1][:,0]>modes[0][:,0],sc1>sc0))
            outs.append(np.ascontiguousarray(out,dtype='f4'))
        self.calls+=1;self.shared+=202*n
        return tuple(outs)
