"""Incremental original R4 asymmetric analog memory.  Each matured independent
probe contributes once; no new training coefficient or horizon."""
from pathlib import Path
import ast, numpy as np, os, ctypes as C
from numba import njit
from collections import Counter
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative'
STATS=Counter()
# Source-to-source transform: retain original equations in the original while
# and query body. Pass existing state rather than resetting it per callback.
def build():
 text=(W/'original_v2/online.py').read_text()
 nodes=[n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name in ('digit','keys','memory')]
 f=nodes[-1];assert f.name=='memory'
 f.name='memory_last'
 for a in ('stats','last','h','lastf'):f.args.args.append(ast.arg(arg=a))
 loop=next(n for n in f.body if isinstance(n,ast.For))
 loop.iter=ast.parse('range(len(t)-1,len(t))',mode='eval').body
 class FinalOutput(ast.NodeTransformer):
  def visit_Subscript(self,n):
   self.generic_visit(n)
   if isinstance(n.value,ast.Name) and n.value.id=='output':
    if isinstance(n.slice,ast.Tuple):n.slice.elts[0]=ast.Constant(0)
    else:n.slice=ast.Constant(0)
   return n
 loop=FinalOutput().visit(loop)
 f.body=ast.parse('horizons=np.array([120000.,900000.,7200000.]);output=np.zeros((1,2,3),np.float32)').body+[loop,ast.Return(ast.Tuple([ast.Name('output',ast.Load()),ast.Name('h',ast.Load()),ast.Name('lastf',ast.Load())],ast.Load()))]
 env=dict(np=np,njit=njit)
 exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(W/'original_v2/online.py'),'exec'),env)
 return env['memory_last']
step=build()
mem=C.CDLL(None).memcmp;mem.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t];mem.restype=C.c_int
class Prefix:
 def __init__(self):self.n=0;self.buffers=None;self.cap=0
 def matches(self,arrs):
  if self.n==0:return True
  if any(len(a)<self.n for a in arrs):return False
  return all(mem(a.ctypes.data,b.ctypes.data,b[:self.n].nbytes)==0 for a,b in zip(arrs,self.buffers))
 def append(self,arrs,n):
  if n>self.cap:
   cap=max(n,256,2*self.cap)
   new=[np.empty((cap,)+a.shape[1:],a.dtype) for a in arrs]
   if self.buffers:
    for a,b in zip(new,self.buffers):a[:self.n]=b[:self.n]
   self.cap=cap;self.buffers=new
  if n>self.n:
   for a,b in zip(arrs,self.buffers):b[self.n:n]=a[self.n:n]
   self.n=n
class Memory:
 def __init__(self,old):
  self.old=old;self.reset()
 def reset(self):
  self.stats=np.zeros((2,3,4,243,4),'f8');self.last=np.zeros((2,3,4,243),'i8');self.h=0;self.lastf=-1;self.prefix=Prefix()
 def __call__(self,*arrs):
  # Previous rows are the actual original, now-matured probe data.
  a=tuple(np.ascontiguousarray(x) for x in arrs)
  if not self.prefix.matches(a):STATS['rebuild']+=1;self.reset()
  old_h=self.h
  out,self.h,self.lastf=step(*a,self.stats,self.last,self.h,self.lastf)
  assert self.h<=len(a[0])-1
  self.prefix.append(a,self.h)
  STATS['calls']+=1;STATS['new_mature_rows']+=self.h-old_h;STATS['original_rows']+=len(a[0])
  if os.getenv('TL_R4_PARITY')=='1':
   np.testing.assert_array_equal(out,self.old(*arrs)[-1:],err_msg=f'R4 n={len(a[0])}');STATS['parity']+=1
  return out
def install(ns):
 ns['mem']=Memory(ns['mem']);return STATS
