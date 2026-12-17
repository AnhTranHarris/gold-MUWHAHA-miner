"""Use the identical original R32--35 arithmetic in incremental compiled kernels.
No labels enter before the original fill+32s release. Original bodies loaded
from pinned files, only allocation and loop bounds changed."""
from pathlib import Path
import ast,numpy as np
from numba import njit
D=Path(__file__).resolve().parent; W=D.parent.parent/'runtime/triple_ledger_cumulative/original_v9'
def step(path,name):
 f=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name)
 loop=next(n for n in f.body if isinstance(n,ast.For))
 # Keep entire original event loop body, pass its persistent state instead
 # of resetting each memory and recomputing every historical event.
 f.name=name+'_next'; f.args.args.extend(ast.arg(arg=k) for k in ('out','slots','last','n','r','vn','vr','j'))
 loop.iter=ast.Call(ast.Name('range',ast.Load()),[ast.BinOp(ast.Call(ast.Name('len',ast.Load()),[ast.Name('dt',ast.Load())],[]),ast.Sub(),ast.Constant(1)),ast.Call(ast.Name('len',ast.Load()),[ast.Name('dt',ast.Load())],[])],[])
 f.body=[loop,ast.Return(ast.Name('j',ast.Load()))];f.decorator_list=[ast.Name('njit',ast.Load())]
 env=dict(np=np,njit=njit);exec(compile(ast.fix_missing_locations(ast.Module(body=[f],type_ignores=[])),str(path),'exec'),env);return env[f.name]
route=step(W/'research.py','route');allocate=step(W/'adaptive.py','allocate')
@njit
def ema(sc,prev,last,ema1,ema2):
 k=np.exp(-min(60.,(last-prev)/30000.));k2=np.exp(-min(60.,(last-prev)/120000.))
 out=np.float32(.6*(sc-ema1)+.4*(sc-ema2));return out,k*ema1+(1-k)*sc,k2*ema2+(1-k2)*sc
class Lane:
 def __init__(self,adaptive):
  self.slots=np.full(3,-1,'i8');self.last=np.full((2,263) if adaptive else 263,-1,'i8');self.n=np.zeros((2,263,2) if adaptive else (263,2));self.r=np.zeros((2,263,2,3) if adaptive else (263,2));self.vn=np.zeros((2,263) if adaptive else 263);self.vr=self.vn.copy();self.j=0;self.out=np.empty(128,'i1')
 def grow(self,i):
  if len(self.out)<=i:self.out=np.resize(self.out,2*len(self.out))
  self.out[i]=-1
 def args(self):return (self.out,self.slots,self.last,self.n,self.r,self.vn,self.vr,self.j)
class Book:
 def __init__(self):
  self.lanes=[Lane(k>=7) for k in range(9)];self.last=None;self.ema1=0.;self.ema2=0.;self.size=128
  self.scores=np.zeros((9,self.size),'f8');self.sides=np.zeros((9,self.size),'i4');self.probs=np.zeros((self.size,2),'f8');self.p35=np.zeros((self.size,2,3),'f8')
 def grow(self,i):
  if i>=self.size:
   n=2*self.size
   def grow(a,axis):
    shape=list(a.shape);shape[axis]=n;b=np.zeros(shape,a.dtype);idx=[slice(None)]*a.ndim;idx[axis]=slice(0,self.size);b[tuple(idx)]=a;return b
   self.scores=grow(self.scores,1);self.sides=grow(self.sides,1);self.probs=grow(self.probs,0);self.p35=grow(self.p35,0);self.size=n
  for lane in self.lanes:lane.grow(i)
class Stream:
 def __init__(self,m):
  self.m=m;self.n=0;self.books=[Book(),Book()];self.prefix=None;self.mature=None;self.resets=0
 def changed(self,r,parent,static,paths):
  n=self.n
  if n>len(r)-1:return True
  if not n:return False
  columns=np.column_stack((r['dt'][:n],r['t'][:n],r['f'][:n],r['sel'][:n],r['base_side'][:n],r['group'][:n],r['p'][:n],parent[:n],static[:n]))
  if not np.array_equal(columns,self.prefix):return True
  k=self.mature[0]
  return not (np.array_equal(r['valid'][:k],self.mature[1]) and np.array_equal(r['y'][:k],self.mature[2]) and np.array_equal(paths[:k],self.mature[3]))
 def remember(self,r,parent,static,paths,n):
  self.prefix=np.column_stack((r['dt'][:n],r['t'][:n],r['f'][:n],r['sel'][:n],r['base_side'][:n],r['group'][:n],r['p'][:n],parent[:n],static[:n]))
  k=int(np.searchsorted(r['t'][:n],int(r['dt'][n-1])-32000,side='right')) if n else 0
  self.mature=(k,r['valid'][:k].copy(),r['y'][:k].copy(),paths[:k].copy())
 def one(self,owner,r,parent,static,paths,i,commit):
  out=[];rr=r[i:i+1];dt=np.ascontiguousarray(r['dt'][:i+1]);t=np.ascontiguousarray(r['t'][:i+1]);g=np.ascontiguousarray(r['group'][:i+1]);g1=np.ascontiguousarray(g[:,1]);y=np.ascontiguousarray(r['y'][:i+1]);valid=np.ascontiguousarray(r['valid'][:i+1])
  for mode,book in enumerate(self.books):
   book.grow(i);b=parent[i:i+1,mode].astype('i4');ss=np.where(b>=0,b,rr['sel'] if mode==0 else rr['base_side']).astype('i4')
   raw=static[i:i+1,20*mode:20*(mode+1)] if static.shape[1]==40 else static[i:i+1,64+mode*439+419:64+(mode+1)*439]
   pred,prob=owner.r['predictions'](rr,ss,raw,np.eye(20),mode)
   score35,p35=owner.score35(rr,ss,raw.reshape(-1,2,10));th=owner.th[mode,self.m]
   mix=float(pred[0][0][0]);now=int(dt[-1])
   if book.last is None:rel=np.float32(0);e1=e2=mix
   else:rel,e1,e2=ema(mix,book.last,now,book.ema1,book.ema2)
   if commit:book.last=now;book.ema1=e1;book.ema2=e2
   pred[2]=(pred[0][0]+.30*np.array([rel],'f4'),pred[2][1]);pred[3]=(pred[0][0]+.20*np.array([rel],'f4'),pred[3][1])
   book.probs[i]=prob[0];book.p35[i]=p35[0]
   for k,(sc,sd) in enumerate(pred):book.scores[k,i]=sc[0];book.sides[k,i]=sd[0]
   for k in (7,8):book.scores[k,i]=score35[0];book.sides[k,i]=ss[0]
   res=[]
   for k,lane in enumerate(book.lanes):
    if self.m==1:res.append(int(b[0]));continue
    # Speculative last offer never commits reservations, EMA or feedback.
    # History decision output is shared but only its uncommitted last slot
    # is written; all other route state uses private scratch.
    args=lane.args() if commit else (lane.out,lane.slots.copy(),lane.last.copy(),lane.n.copy(),lane.r.copy(),lane.vn.copy(),lane.vr.copy(),lane.j)
    if k<7:j=route(dt,t,book.scores[k,:i+1],book.sides[k,:i+1],th[k],g1,y,valid,book.probs[:i+1],k if k in (3,5) else 0,*args)
    else:j=allocate(dt,t,book.scores[k,:i+1],book.sides[k,:i+1],th[k],g,y,valid,paths[:i+1],book.p35[:i+1],k-7,*args)
    if commit:lane.j=j
    res.append(int(lane.out[i]))
   out.extend([*[sc[-1] for sc,sd in pred],*[sd[-1] for sc,sd in pred],*p35[-1].ravel(),score35[-1],*np.nan_to_num(th,nan=0.),*res])
  return np.array(out,'f8')
def install():
 import v9_source,os
 from collections import Counter
 st=Counter();original=v9_source.OriginalV9.policy
 parity=os.getenv('TL_V9_PARITY')=='1'
 def policy(self,m,r,parent,static,paths):
  x=getattr(self,'_v9_exact',None)
  if x is None or x.m!=m or x.changed(r,parent,static,paths):
   st['rebuild']+=1;x=Stream(m);self._v9_exact=x
  n=len(r)-1
  for i in range(x.n,n):
   x.one(self,r,parent,static,paths,i,True)
  x.n=n;x.remember(r,parent,static,paths,n)
  out=x.one(self,r,parent,static,paths,n,False);st['calls']+=1
  if parity:
   np.testing.assert_array_equal(out,original(self,m,r,parent,static,paths),err_msg=f'V9 month {m} row {n}')
   st['parity']+=1
  return out
 v9_source.OriginalV9.policy=policy
 return st
