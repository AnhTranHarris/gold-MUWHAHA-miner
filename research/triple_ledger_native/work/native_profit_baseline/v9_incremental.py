"""Use the identical original R32--35 arithmetic in incremental compiled kernels.
No labels enter before the original fill+32s release. Original bodies loaded
from pinned files, only allocation and loop bounds changed."""
from pathlib import Path
import ast,numpy as np
from numba import njit
D=Path(__file__).resolve().parent; W=D.parent/'runtime/triple_ledger_cumulative/original_v9'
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
def install(State,PARITY,result):
 import v9_source
 original=v9_source.OriginalV9.policy
 def policy(self,m,r,parent,static,paths):
  if m==1:return original(self,m,r,parent,static,paths)
  st=getattr(self,'_v9_state',None)
  if st is None:st=State();self._v9_state=st
  if st.month!=m or len(r)==1:self._books=[Book(),Book()]
  if not st.begin(m,r):return original(self,m,r,parent,static,paths)
  i=len(r)-1;out=[];rr=r[-1:];dt=np.ascontiguousarray(r['dt']);t=np.ascontiguousarray(r['t']);g=np.ascontiguousarray(r['group']);g1=np.ascontiguousarray(g[:,1]);y=np.ascontiguousarray(r['y']);valid=np.ascontiguousarray(r['valid'])
  for mode,book in enumerate(self._books):
   book.grow(i);b=parent[-1:,mode].astype('i4');ss=np.where(b>=0,b,rr['sel'] if mode==0 else rr['base_side']).astype('i4')
   raw=static[-1:,20*mode:20*(mode+1)] if static.shape[1]==40 else static[-1:,64+mode*439+419:64+(mode+1)*439]
   pred,prob=self.r['predictions'](rr,ss,raw,np.eye(20),mode)
   score35,p35=self.score35(rr,ss,raw.reshape(-1,2,10));th=self.th[mode,m]
   mix=float(pred[0][0][0]);now=int(dt[-1])
   if book.last is None:rel=np.float32(0);book.ema1=book.ema2=mix
   else:rel,book.ema1,book.ema2=ema(mix,book.last,now,book.ema1,book.ema2)
   book.last=now
   pred[2]=(pred[0][0]+.30*np.array([rel],'f4'),pred[2][1]);pred[3]=(pred[0][0]+.20*np.array([rel],'f4'),pred[3][1])
   book.probs[i]=prob[0];book.p35[i]=p35[0]
   for k,(sc,sd) in enumerate(pred):book.scores[k,i]=sc[0];book.sides[k,i]=sd[0]
   for k in (7,8):book.scores[k,i]=score35[0];book.sides[k,i]=ss[0]
   res=[]
   for k,lane in enumerate(book.lanes):
    if k<7:lane.j=route(dt,t,book.scores[k,:i+1],book.sides[k,:i+1],th[k],g1,y,valid,book.probs[:i+1],k if k in (3,5) else 0,*lane.args())
    else:lane.j=allocate(dt,t,book.scores[k,:i+1],book.sides[k,:i+1],th[k],g,y,valid,paths,book.p35[:i+1],k-7,*lane.args())
    res.append(result(int(lane.out[i])))
   out.extend([*[sc[-1] for sc,sd in pred],*[sd[-1] for sc,sd in pred],*p35[-1].ravel(),score35[-1],*np.nan_to_num(th,nan=0.),*res])
  out=np.array(out,'f8')
  if PARITY:np.testing.assert_array_equal(out,original(self,m,r,parent,static,paths),err_msg=f'V9 m={m} n={len(r)}')
  return out
 v9_source.OriginalV9.policy=policy
