"""Compute shared, exact, quote-local invariants; preserve both side heads."""
import ctypes as C, pathlib, os, inspect, textwrap, types
from collections import Counter
import numpy as np
D=pathlib.Path(__file__).resolve().parent
lib=C.CDLL(str(D/'_downstream_exact.so'))
P=C.c_void_p;I=C.c_int
lib.tl_prefix.argtypes=[P,I,I,P,P,P];lib.tl_prefix.restype=I
lib.tl_cadence_pair.argtypes=[P,I,P];lib.tl_cadence_pair.restype=I
STATS=Counter()
def ptr(x):return x.ctypes.data
def checked(a,b):
 if a.dtype!=b.dtype or a.shape!=b.shape or a.tobytes()!=b.tobytes():
  raise AssertionError(('downstream exact mismatch',a.shape,np.max(np.abs(a-b))))
def prefix(owner,q):
 n=len(q);k=max(1,owner.n)
 if n>k:
  assert lib.tl_prefix(ptr(q),k,n,ptr(owner.path),ptr(owner.var),ptr(owner.start))
  STATS['prefix_new_ticks']+=n-k
 owner.n=max(owner.n,n);STATS['prefix_requests']+=1
 return owner.path[:n],owner.var[:n],owner.start[:n]
def cadence(owner,d,out):
 assert lib.tl_cadence_pair(ptr(owner.q),d,ptr(out))
 STATS['paired_cadence']+=1
 STATS['duplicate_window_traversals_avoided']+=4
 if os.getenv('TL_WARM_PARITY')=='1':
  expected=np.empty_like(out)
  i=np.array([d,d],'i4');sd=np.array([0,1],'i1')
  owner.ca.cadence(ptr(owner.q[:d+1]),ptr(i),ptr(sd),2,ptr(expected))
  checked(out,expected);STATS['cadence_parity']+=1
def install():
 from protected_port import Prefix,Protected
 old=Prefix.__call__
 # Optional independent witness uses a separate prefix state, never model data.
 def invoke(self,q):
  if os.getenv('TL_WARM_PARITY')=='1':
   if not hasattr(self,'_prefix_witness'):self._prefix_witness=Prefix(len(self.path))
   ref=old(self._prefix_witness,q)
   out=prefix(self,q)
   for a,b in zip(out,ref):checked(a,b)
   STATS['prefix_parity']+=1
   return out
  return prefix(self,q)
 Prefix.__call__=invoke
 body=textwrap.dedent(inspect.getsource(Protected.issue));anchor="xx=np.empty((2,38),'f4');i=np.array([d,d],'i4');sd=np.array([0,1],'i1');self.ca.cadence(ptr(self.q[:d+1]),ptr(i),ptr(sd),2,ptr(xx))"
 assert body.count(anchor)==1
 body=body.replace(anchor,"xx=np.empty((2,38),'f4');cadence(self,d,xx)")
 g=dict(Protected.issue.__globals__,cadence=cadence)
 exec(compile(body,'<exact paired cadence>','exec'),g);Protected.issue=g['issue']

def recent_protection_history(fills,q,j):
 """Original cadence only observes 14s counts and most recent timestamp.
 Never read a future quote or alter the last-entry age (capped at 30s).
 """
 from bisect import bisect_left
 hi=bisect_left(fills,j)
 if not hi:return np.empty(0,'i8')
 lower=int(np.searchsorted(q['t'][:j+1],q['t'][j]-14000,'left'))
 lo=min(hi-1,bisect_left(fills,lower,0,hi))
 STATS['cadence_history_rows_avoided']+=lo
 return q['t'][np.asarray(fills[lo:hi],'i4')]

def install_plerci():
 """Pin source-exact bind/forecast methods; use resident ABI and shared precontext."""
 import ast
 from protected_port import Protected,Protection
 orig=Protection.bind;g=dict(orig.__globals__)
 # prepare_forecasts loads the original class via AST; inspect cannot reliably fetch it.
 src=pathlib.Path(g['R'])/'protected_inference_helpers.py'
 node=next(n for c in ast.parse(src.read_text()).body if isinstance(c,ast.ClassDef) and c.name=='Protection' for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='bind')
 body=textwrap.dedent(ast.get_source_segment(src.read_text(),node))
 # ast.get_source_segment preserves continuation indentation; parse from AST then unparse.
 body=ast.unparse(node)
 libline=next(l for l in body.splitlines() if "e = C.CDLL" in l)
 # unparse splits semicolon statements into independent lines. Replace only loads and prototypes.
 begin=body.index(libline)
 finish=body.index('    j = np.full',begin)
 oldblock=body[begin:finish]
 assert all(k in oldblock for k in ('shock.so','geometry.so','sequence.so','cadence.so','argtypes'))
 # Original ctypes library mappings are immutable and resident for the duration.
 e=C.CDLL(str(g['R']/'plerci/shock.so'));geo=C.CDLL(str(g['R']/'early_e07/geometry.so'));se=C.CDLL(str(g['R']/'plerci_seq/sequence.so'))
 e.events.argtypes=[P,I,P,P,I,P,P,P];e.precontext.argtypes=[P,P,I,P];geo.geom.argtypes=[P,I,P,P,I,P,P,P];se.prefix.argtypes=[P,P,P,I,P,P,P]
 body=body[:begin]+'    e,g,se = _resident_libs\n    _stats["resident_bind_calls"] += 1\n'+body[finish:]
 anchor='    e.precontext(ptr(q), ptr(f), n, ptr(self.pre))'
 assert body.count(anchor)==1
 body=body.replace(anchor,'''    if n and n % 2 == 0 and np.array_equal(f[::2], f[1::2]):
        ff = np.ascontiguousarray(f[::2])
        pre = np.empty((len(ff),18),'f4')
        e.precontext(ptr(q), ptr(ff), len(ff), ptr(pre))
        self.pre = np.repeat(pre, 2, axis=0)
        _stats['same_fill_precontext_avoided'] += len(ff)
    else:
        e.precontext(ptr(q), ptr(f), n, ptr(self.pre))''')
 g.update(_resident_libs=(e,geo,se),_stats=STATS)
 exec(compile(body,'<protected source shared precontext>','exec'),g)
 new=g['bind']
 def bind(self,q,f,s):
  new(self,q,f,s)
  if os.getenv('TL_WARM_PARITY')=='1':
   from types import SimpleNamespace
   # bind only writes geometry attributes; no frozen model work or trade state.
   ref=SimpleNamespace();orig(ref,q,f,s)
   for k in ('off','j','typ','x','i','geo','pre','seq'):checked(getattr(self,k),getattr(ref,k))
   STATS['bind_parity']+=1
 Protection.bind=bind
 body=textwrap.dedent(inspect.getsource(Protected.forecast))
 anchor="n=np.searchsorted(self.fills,j,'left');hh=np.asarray(self.fills[:n],'i4');history=q['t'][hh]"
 assert body.count(anchor)==1
 body=body.replace(anchor,"history=recent_protection_history(self.fills,q,j)")
 g=dict(Protected.forecast.__globals__,recent_protection_history=recent_protection_history)
 exec(compile(body,'<bounded protection cadence>','exec'),g);Protected.forecast=g['forecast']
