"""Finite-state multi-marginal Schrödinger bridge.
Physical empirical log-price diffusion; invertible Mobius coordinate z=tanh(x/(2s)).
IPFP minimizes path KL under prescribed earlier-observed checkpoint marginals.
No risk-neutral pricing drift, no hindsight endpoints, no order authority.
"""
import numpy as np
from scipy.special import ndtr
from pathlib import Path
import ctypes as C
T=np.r_[5,10,np.arange(15,31)]
LV=np.array([150,300,500]); N=len(T)
EDGES=np.array([-999.5,-499.5,-299.5,-149.5,-99.5,-49.5,-.5,.5,49.5,99.5,149.5,299.5,499.5,999.5])
S=len(EDGES)+1
CENTER=np.r_[-1300,(EDGES[:-1]+EDGES[1:])/2,1300]
SCALE=300.
Z=np.tanh(EDGES/(2*SCALE))
# inverse map must recover physical cents exactly (up to float arithmetic).
np.testing.assert_allclose(2*SCALE*np.arctanh(Z),EDGES,rtol=1e-13,atol=1e-12)
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
LIB=C.CDLL(str(Path(__file__).resolve().parent/'bridge_path.so'))
for f in (LIB.contexts,LIB.labels):
 f.argtypes=[C.c_void_p,C.c_int64,C.c_void_p,C.c_int64,C.c_void_p];f.restype=C.c_int
def context(q,d):
 d=np.ascontiguousarray(d,'i8');r=np.empty((len(d),6),'f8');assert LIB.contexts(q.ctypes.data,len(q),d.ctypes.data,len(d),r.ctypes.data)==0;return r
def labels(q,f):
 f=np.ascontiguousarray(f,'i8');r=np.empty((len(f),48),'i8');assert LIB.labels(q.ctypes.data,len(q),f.ctypes.data,len(f),r.ctypes.data)==0
 return r[:,:36].reshape(-1,2,N),r[:,36:38],r[:,38:40],r[:,40:46].reshape(-1,2,3),r[:,46].astype(bool),r[:,47]
def bins(x):return np.searchsorted(EDGES,x)
def kernel(c,side,jump=False):
 p,spread,vol,drift,jump_rate,age=map(float,c)
 # Reference GBM for executable bid/ask-side underlying; map between log-price and cash using side-specific affine payoff.
 sign=1 if side==0 else -1;entry=p+sign*spread/2
 start=-spread-2
 cen=entry+sign*(CENTER+2);edge=entry+sign*(2*SCALE*np.arctanh(Z)+2)
 log0=np.log(cen);logedge=np.log(edge)
 # empirical log-price drift estimated from prior quote changes; Ito correction in log dynamics
 mu=drift/p-.5*(vol/p)**2;sig=max(vol,1.)/p
 def step(dt):
  z=(logedge[None,:]-log0[:,None]-mu*dt)/(sig*np.sqrt(dt))
  cdf=ndtr(z) if side==0 else ndtr(-z)
  P=np.diff(np.column_stack([np.zeros(S),cdf,np.ones(S)]),axis=1)
  if jump:
   # Robust jump mixture: a centered broad log-increment component, not an extra fabricated quote.
   w=np.clip(1-np.exp(-max(jump_rate,.002)*dt),.005,.25)
   jcdf=ndtr(z/3.) if side==0 else ndtr(-z/3.)
   P=(1-w)*P+w*np.diff(np.column_stack([np.zeros(S),jcdf,np.ones(S)]),axis=1)
  P=np.maximum(P,1e-12);return P/P.sum(1,keepdims=True)
 mats=np.stack([step(dt) for dt in np.diff(np.r_[0,T])]);initial=np.zeros(S);initial[bins(start)]=1.
 return initial,mats
def marginal_reference(start,K):
 out=[];a=start
 for k in K:a=a@k;out.append(a)
 return np.stack(out)
def marginals(stage,weights,prior,prior_mass=12.):
 # A proper positive marginal law, regularized toward the physical reference.
 weights=np.asarray(weights,'f8');b=bins(stage)
 z=np.stack([np.bincount(b[:,h],weights=weights,minlength=S) for h in range(N)]).astype("f8")
 z+=prior_mass*prior;z+=1e-8
 return z/z.sum(1,keepdims=True)
def bridge(start,K,target,tol=2e-6,max_iter=180):
 """IPFP updates one time potential at a time with exact forward/backward messages.
    All times updated per sweep, backward messages from the old (later) potentials.
    Returns Doob transitions, marginal residual and sweeps. Reject nonconvergence."""
 U=np.ones((N,S));err=np.inf
 for it in range(1,max_iter+1):
  B=np.ones((N,S))
  for h in range(N-2,-1,-1):
   v=K[h+1]@(U[h+1]*B[h+1]);B[h]=v/v.sum()
  a=start.copy()
  for h in range(N):
   pred=a@K[h];m=pred*U[h]*B[h];m/=m.sum()
   U[h]*=target[h]/np.maximum(m,1e-280);U[h]/=U[h].max()
   a=pred*U[h];a/=a.sum()
  if it%4==0 or it==max_iter:
   B.fill(1)
   for h in range(N-2,-1,-1):
    v=K[h+1]@(U[h+1]*B[h+1]);B[h]=v/v.sum()
   A=start.copy();P=[];actual=[]
   for h in range(N):
    x=K[h]*(U[h]*B[h])[None,:];x/=x.sum(1,keepdims=True);P.append(x);A=A@x;actual.append(A)
   err=float(np.max(np.abs(np.array(actual)-target)))
   if err<tol:return np.stack(P),err,it
 return np.stack(P),err,it
def events(start,K):
 # Flags 1 adverse,2 profitable within zone,4 profit after adverse.
 out=np.empty((3,3))
 for k,level in enumerate(LV):
  a=np.zeros((8,S));a[0]=start
  for h,t in enumerate(T):
   b=a@K[h];a.fill(0)
   for state in range(8):
    new=state|(CENTER<=-level).astype('i8')
    if t>=15:
     hit=CENTER>=level
     new=new|np.where(hit,2,0)|np.where(hit&((new&1)>0),4,0)
    np.add.at(a,(new,np.arange(S)),b[state])
  v=a.sum(1);out[k]=[v[[1,3]].sum(),v[[2,3,6,7]].sum(),v[[5,7]].sum()]
  # Destructive = adverse and no subsequent profitable recovery; profitable = any zone target; recovered.
  assert abs(v.sum()-1)<1e-9
 return out
def empirical(flags,weights,prior=None):
 weights=np.asarray(weights,'f8');a=np.stack([((flags&1)>0)&((flags&4)==0),(flags&2)>0,(flags&4)>0],axis=-1)
 p=np.full((3,3),.5) if prior is None else prior
 return (np.einsum('n,nij->ij',weights,a)+4*p)/(weights.sum()+4)
def truth(flags):return np.stack([((flags&1)>0)&((flags&4)==0),(flags&2)>0,(flags&4)>0],axis=-1)
from scipy.optimize import minimize
_DUAL=C.CDLL(str(Path(__file__).resolve().parent/'bridge_dual.so')).dual_fg
_DUAL.argtypes=[C.c_int,C.c_int]+[C.c_void_p]*8;_DUAL.restype=C.c_int
# Signature: start,K,target,active,x,value,grad,out (8 pointers)
def solve_dual(start,K,target,anchors=(5,15,30),tol=2e-6,maxiter=500):
 start=np.ascontiguousarray(start,'f8');K=np.ascontiguousarray(K,'f8');target=np.ascontiguousarray(target,'f8')
 active=np.ascontiguousarray(np.isin(T,anchors),'i4');dim=int(active.sum())*(S-1)
 def fn(x,out=None):
  x=np.ascontiguousarray(x,'f8');g=np.empty(dim);v=np.empty(1)
  status=_DUAL(N,S,start.ctypes.data,K.ctypes.data,target.ctypes.data,active.ctypes.data,x.ctypes.data,v.ctypes.data,g.ctypes.data,None if out is None else out.ctypes.data)
  if status:raise FloatingPointError(status)
  return float(v[0]),g
 sol=minimize(fn,np.zeros(dim),jac=True,method='L-BFGS-B',bounds=[(-150,150)]*dim,options={'maxiter':maxiter,'gtol':1e-8,'ftol':1e-15,'maxcor':12})
 P=np.empty_like(K);v,g=fn(sol.x,P);m=marginal_reference(start,P);err=float(np.max(abs(m[active>0]-target[active>0])))
 return P,err,int(sol.nit)
from scipy.special import logsumexp
def solve_relaxed(start,K,target,anchors=(5,15,30),strength=8.,tol=2e-6,maxiter=300):
 """Penalized multi-marginal bridge: KL(P||R)+lambda sum KL(P_t||nu_t).
 Convex dual log partition + lambda logsumexp(log nu-phi/lambda).
 This solves a distinct soft constraint problem, not an exact marginal claim."""
 start=np.ascontiguousarray(start,'f8');K=np.ascontiguousarray(K,'f8');target=np.ascontiguousarray(target,'f8')
 active=np.ascontiguousarray(np.isin(T,anchors),'i4');tar=target[active>0];n=len(tar);dim=n*(S-1)
 def fn(x,out=None):
  x=np.ascontiguousarray(x,'f8');g=np.empty(dim);v=np.empty(1)
  status=_DUAL(N,S,start.ctypes.data,K.ctypes.data,target.ctypes.data,active.ctypes.data,x.ctypes.data,v.ctypes.data,g.ctypes.data,None if out is None else out.ctypes.data)
  if status:raise FloatingPointError(status)
  phi=np.column_stack([x.reshape(n,S-1),np.zeros(n)])
  z=np.log(tar)-phi/strength;ln=logsumexp(z,axis=1);m=np.exp(z-ln[:,None])
  value=v[0]+np.sum(phi*tar)+strength*np.sum(ln)
  grad=g+(tar[:,:-1]-m[:,:-1]).ravel()
  return float(value),grad
 sol=minimize(fn,np.zeros(dim),jac=True,method='L-BFGS-B',options={'maxiter':maxiter,'gtol':1e-8,'ftol':1e-15,'maxcor':12})
 P=np.empty_like(K);v,g=fn(sol.x,P)
 # Full gradient (last coordinate constrained by sum=1); expose both errors.
 gg=g.reshape(n,S-1);err=float(max(np.max(np.abs(gg)),np.max(np.abs(gg.sum(1)))))
 residual=float(np.max(abs(marginal_reference(start,P)[active>0]-tar)))
 return P,err,int(sol.nit),residual
def solve_soft_ipfp(start,K,target,anchors=(5,15,30),strength=8.,tol=2e-6,max_iter=240):
 """Exact coordinate minimizers of the penalized Schrödinger dual.
 The power λ/(λ+1) is derived from stationarity, not a fitted weight."""
 act=np.isin(T,anchors);U=np.ones((N,S));power=strength/(1+strength)
 err=np.inf
 for it in range(1,max_iter+1):
  B=np.ones((N,S))
  for h in range(N-2,-1,-1):
   v=K[h+1]@(U[h+1]*B[h+1]);B[h]=v/v.sum()
  a=start.copy()
  for h in range(N):
   pred=a@K[h]
   if act[h]:
    logu=power*(np.log(target[h])-np.log(np.maximum(pred*B[h],1e-280)))
    U[h]=np.exp(logu-logu.max())
   a=pred*U[h];a/=a.sum()
  if it%4==0 or it==max_iter:
   B.fill(1)
   for h in range(N-2,-1,-1):
    v=K[h+1]@(U[h+1]*B[h+1]);B[h]=v/v.sum()
   P=np.stack([k*(u*b)[None,:] for k,u,b in zip(K,U,B)]);P/=P.sum(2,keepdims=True)
   m=marginal_reference(start,P);logt=np.log(target[act])-np.log(U[act])/strength
   desired=np.exp(logt-logsumexp(logt,axis=1,keepdims=True))
   err=float(np.max(abs(m[act]-desired)))
   residual=float(np.max(abs(m[act]-target[act])))
   if err<tol:return P,err,it,residual
 return P,err,it,residual
