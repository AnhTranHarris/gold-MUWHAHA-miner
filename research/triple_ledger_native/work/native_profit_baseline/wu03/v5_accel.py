"""Original V5 adaptive and local memory, with speculative last query.
All source heads, features, scores and thresholds remain original."""
from pathlib import Path
import os,ast,numpy as np
from numba import njit
from collections import Counter
from r4_memory import Prefix
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative'
STATS=Counter()
# Compile source online loops with state passed by caller and adjustable row
# range. This preserves the original arithmetic and release rules.
def build(name):
 f=next(n for n in ast.parse((W/'original_v5'/name).read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='online')
 if name=='research.py':
  state=('loss','cnt','glob','gc','j');init='n,k=p.shape;gmax=54;out=np.empty(n)'
 else:state=('res','cnt','j');init='n=len(t);out=pred.copy()'
 # Use one shared output array to preserve ALL original outputs, not a
 # fabricated history.  A speculative last result uses scratch accumulators.
 f.name='advance';f.args.args.extend(ast.arg(arg=k) for k in (*state,'start','end','out'))
 loop=next(n for n in f.body if isinstance(n,ast.For))
 loop.iter=ast.parse('range(start,end)',mode='eval').body
 setup=ast.parse('n,k=p.shape;gmax=54' if name=='research.py' else 'n=len(t)').body
 f.body=setup+[loop,ast.Return(ast.Tuple([ast.Name(k,ast.Load()) for k in state],ast.Load()))]
 env=dict(np=np,njit=njit)
 exec(compile(ast.fix_missing_locations(ast.Module(body=[f],type_ignores=[])),name,'exec'),env)
 return env['advance']
global_step=build('research.py');local_step=build('local_authority.py')
class Online:
 def __init__(self,old,kind):
  self.old=old;self.kind=kind;self.reset()
 def reset(self):
  self.prefix=Prefix();self.n=0;self.capacity=0;self.results=None;self.state=None
 def __call__(self,*args):
  aa=tuple(np.ascontiguousarray(a) for a in args);n=len(aa[0]);c=n-1
  if c<self.n or not self.prefix.matches(aa):
   self.reset();STATS[self.kind+'_rebuild']+=1
  if self.state is None:
   self.state=(np.zeros((54,aa[0].shape[1])),np.zeros(54),np.zeros(aa[0].shape[1]),0.,0) if self.kind=='global' else (np.zeros((32,4)),np.zeros(32),0)
  if n>self.capacity:
   cap=max(n,256,2*self.capacity);new=np.empty((cap,)+(() if self.kind=='global' else (4,)),'f8')
   if self.results is not None:new[:self.n]=self.results[:self.n]
   self.results=new;self.capacity=cap
  fun=global_step if self.kind=='global' else local_step
  if c>self.n:
   self.state=fun(*aa,*self.state,self.n,c,self.results)
   self.prefix.append(aa,c);self.n=c
  scratch=tuple(x.copy() if isinstance(x,np.ndarray) else x for x in self.state)
  fun(*aa,*scratch,c,n,self.results)
  out=self.results[:n].copy()
  STATS[self.kind+'_calls']+=1
  if os.getenv('TL_V5_PARITY')=='1':
   np.testing.assert_array_equal(out,self.old(*args),err_msg=f'{self.kind} n={n}');STATS[self.kind+'_parity']+=1
  return out
class Local:
 def __init__(self,owner,old):
  self.owner=owner;self.old=old;self.prefix=Prefix();self.rows=[];self.online=Online(owner.online,'local')
 def __call__(self,raw,seq,meta,y,v,cache):
  a=tuple(np.ascontiguousarray(x) for x in (raw,seq,meta));n=len(raw);c=n-1
  if c<len(self.rows) or not self.prefix.matches(a):
   self.rows=[];self.prefix=Prefix();STATS['local_static_rebuild']+=1
  def get(i):
   k=(int(meta[i,0]),raw[i].tobytes(),seq[i].tobytes());r=cache.get(k)
   if r is None:r=self.owner.calculate(raw[i:i+1],seq[i:i+1],meta[i:i+1],y[i:i+1],np.zeros((1,2),bool))[0];cache[k]=r;STATS['local_new_static']+=1
   return r
  for i in range(len(self.rows),c):self.rows.append(get(i))
  self.prefix.append(a,c)
  # Only current and newly matured static rows are calculated.  Allocate
  # the original input surfaces from the cached single-row native outputs.
  z=np.stack(self.rows+[get(c)]);g=z[:,106].astype('i8');p=np.ascontiguousarray(z[:,111:115]);valid=v[:,1]&(meta[:,1]-meta[:,0]<=2000)
  p2=self.online(p,meta[:,1].copy(),meta[:,0].copy(),valid,self.owner.targets(y),g)
  out=z[-1].copy();out[115:119]=p2[-1];d2=.65*(p2[-1,2]-p2[-1,0])+.35*(p2[-1,3]-p2[-1,1]);r=raw[-1:];b=self.owner.basis(dict(ps=r[:,:5],base=r[:,5],opp=r[:,6:8],diff=r[:,8:21],context=r[:,21:29]))
  prob=self.owner.au['fit']['Static_fusion'].predict_proba(np.clip(self.owner.au['scaler'].transform(b),-6,6))[0,1];out[122]=d2>0;out[123]=(d2+.35*(prob-.5))>0
  STATS['local_static_calls']+=1
  if os.getenv('TL_V5_PARITY')=='1':
   np.testing.assert_array_equal(out,self.old(raw,seq,meta,y,v,cache));STATS['local_static_parity']+=1
  return out
def install(ns):
 v5=ns['v5'];lc=ns['lc'];g=v5.score.__globals__;g['online']=Online(g['online'],'global');lc.prefix_cached=Local(lc,lc.prefix_cached);return STATS
