"""Trusted chronological projection consumer. Only use with policy_projection's
strict-prior immutable native columns; arbitrary historical arrays use original APIs."""
from pathlib import Path
import ctypes as C, os, copy, inspect, textwrap
from collections import Counter
import numpy as np
import v9_source,v10_source,v11_source,v11_event_source,v9_exact
from v9_exact import Stream
P=C.c_void_p;I=C.c_int
lib=C.CDLL(str(Path(__file__).with_name('native.so')))
for name,types,ret in (
 ('tl_create',[I],P),('tl_free',[P,I],None),
 ('tl_route10',[P,I,I]+[P]*5,I),('tl_route11',[P,I,I]+[P]*5,I),
 ('tl_union',[P,I,I,I,I,I]+[P]*7,I)):
 f=getattr(lib,name);f.argtypes=types;f.restype=ret
STATS=Counter()
ORIGINAL=(v9_source.OriginalV9.policy,v10_source.OriginalV10.policy,v11_source.OriginalV11.policy,v11_event_source.OriginalEvents.policy)
def ptr(x):return x.ctypes.data
def strict(r,d):
 n=len(r)
 while n and r['f'][n-1]>=d:n-=1
 return n
def stable(r,d,old,last,provisional):
 # The preceding source projection retains an already committed fill at d
 # if the native clock reverses by exactly one quote. That observed row is
 # still present, distinct from the provisional d+1 row.
 n=strict(r,d)
 if old>n:
  if old>len(r)-int(provisional) or last!=d or int(r['f'][old-1])!=last:
   raise RuntimeError('observed source prefix contracted')
  n=old
 return n
def frontier(r):
 if not len(r):raise ValueError('missing provisional current row')
 return int(r['f'][-1])-1
def verify(name,out,ref):
 np.testing.assert_array_equal(out,ref,err_msg=name)
 STATS[name+'_checks']+=1
def rows_layout(a,dtype):
 if a.ndim!=1 or a.dtype!=dtype or not a.flags.c_contiguous:raise ValueError('unsupported source row ABI')
def layout(a,dtype,width):
 if a.dtype!=np.dtype(dtype) or a.ndim!=2 or a.shape[1]!=width or not a.flags.c_contiguous:raise ValueError('unsupported projected columns')
 return a
# Retain original Numba route/allocate steps and exact scoring/EMA arithmetic.
# Structured fields are zero-copy views rather than a freshly packed prefix.
s=textwrap.dedent(inspect.getsource(Stream.one))
assert s.count('np.ascontiguousarray(')==6
s=s.replace('np.ascontiguousarray(', 'np.asarray(').replace('np.eye(20)','IDENTITY')
scope=dict(Stream.one.__globals__,IDENTITY=np.eye(20))
exec(compile(s,'<V9 exact projected row step>','exec'),scope)
one=scope['one']
class Direct9(Stream):
 def __init__(self,m):
  super().__init__(m);self.lastfill=-1
 def shadow(self):
  z=copy.copy(self);z.books=[]
  for book in self.books:
   b=copy.copy(book);b.lanes=[]
   for lane in book.lanes:
    l=copy.copy(lane)
    for k in ('slots','last','n','r','vn','vr'):setattr(l,k,getattr(l,k).copy())
    b.lanes.append(l)
   z.books.append(b)
  return z
 def evaluate(self,owner,r,p,s,y):
  n=stable(r,frontier(r),self.n,self.lastfill,True)
  if n<self.n or (self.n and r['f'][self.n-1]!=self.lastfill):raise RuntimeError('V9 committed frontier changed')
  for i in range(self.n,n):one(self,owner,r,p,s,y,i,True)
  STATS['v9_commits']+=n-self.n;self.n=n
  if n:self.lastfill=int(r['f'][n-1])
  # The source clock can expose a current fill and then return one ordinal.
  # All such rows remain private state; only strict-prior fills commit.
  if len(r)==n+1:return one(self,owner,r,p,s,y,n,False)
  z=self.shadow()
  for i in range(n,len(r)-1):one(z,owner,r,p,s,y,i,True)
  return one(z,owner,r,p,s,y,len(r)-1,False)
class Native:
 def __init__(self,m,kind):
  self.m=m;self.kind=kind;self.h=lib.tl_create(kind);self.n=0;self.e=0;self.f=-1;self.ef=-1
  if not self.h:raise MemoryError('route state')
 def __del__(self):
  if getattr(self,'h',None):lib.tl_free(self.h,self.kind)
 def check(self,r,n,e=None,ne=0):
  if n<self.n or (self.n and r['f'][self.n-1]!=self.f):raise RuntimeError('native committed frontier changed')
  if e is not None and (ne<self.e or (self.e and e['f'][self.e-1]!=self.ef)):raise RuntimeError('event committed frontier changed')
 def update(self,r,n,e=None,ne=0):
  STATS[('union' if self.kind==12 else f'v{self.kind}')+'_commits']+=n-self.n+ne-self.e
  self.n=n;self.e=ne
  if n:self.f=int(r['f'][n-1])
  if ne:self.ef=int(e['f'][ne-1])
def state(owner,m,kind):
 s=getattr(owner,'_projection_route',None)
 if s is None or s.m!=m:
  s=Native(m,kind);owner._projection_route=s
 return s
def thresholds(owner,m):
 key=('_direct_th',m)
 cache=getattr(owner,'_route_thresholds',None)
 if cache is None:cache={};owner._route_thresholds=cache
 if key not in cache:cache[key]=np.ascontiguousarray([owner.th[mode,m] for mode in (0,1)],'f8')
 return cache[key]
def v9(owner,m,r,p,s,y):
 rows_layout(r,v9_source.ROW)
 z=getattr(owner,'_direct9',None)
 if z is None or z.m!=m:z=Direct9(m);owner._direct9=z
 out=z.evaluate(owner,r,p,s,y);STATS['v9_calls']+=1
 if os.getenv('TL_ROUTE_PARITY')=='1':verify('v9',out,ORIGINAL[0](owner,m,r,p,s,y))
 return out
def native(owner,m,r,p,a,k):
 rows_layout(r,v9_source.ROW)
 STATS[f'v{k}_calls']+=1
 # The exact original cold-start rule (all lanes inherit parent) consumes
 # only the current row. No initialized future bundle enters inference.
 if m==1:
  out=np.repeat(p[-1,[0,2] if k==10 else [4,9]].astype('i1'),17 if k==10 else 9).astype('f8')
 else:
  layout(p,'f4',4 if k==10 else 10);layout(a,'f4',244 if k==10 else 32)
  s=state(owner,m,k);n=stable(r,frontier(r),s.n,s.f,True);s.check(r,n);out=np.empty(34 if k==10 else 18,'f8')
  f=lib.tl_route10 if k==10 else lib.tl_route11
  if not f(s.h,len(r),n,ptr(r),ptr(p),ptr(a),ptr(thresholds(owner,m)),ptr(out)):raise RuntimeError(f'V{k} exact route failure')
  s.update(r,n)
 if os.getenv('TL_ROUTE_PARITY')=='1':verify(f'v{k}',out,ORIGINAL[k-9](owner,m,r,p,a))
 return out
def v10(owner,m,r,p,a):return native(owner,m,r,p,a,10)
def v11(owner,m,r,p,a):return native(owner,m,r,p,a,11)
def events(owner,m,r,e,p,a,kind):
 rows_layout(r,v9_source.ROW);rows_layout(e,v11_event_source.E)
 STATS['union_calls']+=1
 if m==1:out=np.repeat(p[-1,[1,5]].astype('i4'),7) if kind==0 else np.full(14,-1,'i4')
 else:
  layout(p,'f4',8);layout(a,'f4',12)
  d=frontier(r if kind==0 else e);s=state(owner,m,12);n=stable(r,d,s.n,s.f,kind==0);ne=stable(e,d,s.e,s.ef,kind==1);s.check(r,n,e,ne)
  out=np.empty(14,'i4');nth=np.ascontiguousarray([owner.nth[k,m] for k in (0,1)],'f8')
  if not lib.tl_union(s.h,len(r),len(e),n,ne,kind,ptr(r),ptr(e),ptr(p),ptr(a),ptr(thresholds(owner,m)),ptr(nth),ptr(out)):raise RuntimeError('V11 exact union failure')
  s.update(r,n,e,ne)
 if os.getenv('TL_ROUTE_PARITY')=='1':verify('union',out,ORIGINAL[3](owner,m,r,e,p,a,kind))
 return out
def install():
 v9_source.OriginalV9.policy=v9;v10_source.OriginalV10.policy=v10;v11_source.OriginalV11.policy=v11;v11_event_source.OriginalEvents.policy=events
