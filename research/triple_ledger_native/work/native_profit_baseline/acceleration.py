"""Persistent exact original V10 and V11 route state, no policy simplification.
Diagnostic --parity checks compare full original output at each callback."""
from pathlib import Path
import ctypes as C, os, numpy as np
P=C.c_void_p;I=C.c_int;F=C.c_double
D=Path(__file__).resolve().parent
lib=C.CDLL(str(D/'native_routes.so'))
for name,args,rest in [('route_create',[I],P),('route_free',[P,I],None),('route10_next',[P,I]+[P]*8+[F,I,I],I),('route11_next',[P,I]+[P]*4+[F,I],I),('adaptive11_next',[P,I]+[P]*11+[F,F,I,I],I)]:
 f=getattr(lib,name);f.argtypes=args;f.restype=rest
ptr=lambda a:a.ctypes.data
def packed(a,dt=None):return np.ascontiguousarray(a,dtype=dt)
PARITY=os.getenv('TL_INCREMENTAL_PARITY')=='1'
from collections import Counter
STATS=Counter()
class State:
 def __init__(self):
  self.handles={};self.month=None;self.n=0;self.fallback=False;self.mature=0;self.valid=np.empty(0,'i4');self.y=np.empty((0,2),'i4')
 def close(self):
  for k,(kind,h) in self.handles.items():lib.route_free(h,kind)
  self.handles.clear()
 def __del__(self):self.close()
 def begin(self,m,r):
  n=len(r);committed=n-1
  # Native source probes may be speculative and repeated before a fill.
  # Commit only the received previous probes, never the last hypothetical row.
  # A changed known prefix or delayed maturity rebuilds from ORIGINAL inputs.
  if self.month!=m:
   self.close();self.month=m;self.n=0;self.mature=0;self.valid=np.empty(0,'i4');self.y=np.empty((0,2),'i4');self.ids=np.empty(0,'i4')
  reset=(committed<self.n or not np.array_equal(r['f'][:self.n],self.ids))
  if self.mature and (not np.array_equal(r['valid'][:self.mature],self.valid) or not np.array_equal(r['y'][:self.mature],self.y)):
   STATS['late_maturity_revision']+=1;reset=True
  if reset:self.close();STATS['prefix_rebuild']+=1
  self.n=committed;self.ids=r['f'][:committed].copy()
  self.mature=min(max(0,committed-1),int(np.searchsorted(r['t'][:committed],int(r['dt'][committed-1])-32000,side='right'))) if committed else 0
  self.valid=r['valid'][:self.mature].copy();self.y=r['y'][:self.mature].copy()
  return True
 def get(self,key,kind):
  if key not in self.handles:self.handles[key]=(kind,lib.route_create(kind))
  return self.handles[key][1]
def result(v):
 if v not in (-1,0,1):raise ValueError(f'original incremental route error: {v}')
 return int(v)
def install_native():
 import v10_source as v10,v11_source as v11
 p10=v10.OriginalV10.policy;p11=v11.OriginalV11.policy
 def run10(self,m,r,parent,static):
  if m==1:return p10(self,m,r,parent,static)
  st=getattr(self,'_incremental_state',None)
  if st is None:st=State();self._incremental_state=st
  if not st.begin(m,r):
   STATS["v10_fallback"]+=1;return p10(self,m,r,parent,static)
  STATS["v10_incremental"]+=1
  n=len(r);dt,t,g,y,valid=[packed(r[k]) for k in ('dt','t','group','y','valid')]
  assert static.dtype==np.float32 and static.flags.c_contiguous;stride=static.shape[1];res=[]
  for mode in (0,1):
   b=packed(parent[:,2*mode],'i1');base=packed(np.where(b>=0,b,parent[:,2*mode+1]>0),'i1');th=self.th[mode,m];a=static[:,122*mode:122*(mode+1)]
   for k,typ in enumerate(v10.TYPES+v10.ET):
    res.append(result(lib.route10_next(st.get((mode,k),10),n,*map(ptr,(dt,t,g,base,b,a[:,8*k:],y,valid)),th[k],typ,stride)))
   s0=packed(a[:,120],'i1');s1=packed(a[:,121],'i1')
   res.extend([int(s0[-1]) if b[-1]>=0 else -1,int(s1[-1]) if b[-1]>=0 else -1,result(lib.route10_next(st.get((mode,14),10),n,*map(ptr,(dt,t,g,s0,b,a[:,112:],y,valid)),th[18],0,stride))])
  out=np.array(res,'f8')
  if PARITY:np.testing.assert_array_equal(out,p10(self,m,r,parent,static),err_msg=f'V10 mode month {m} n {n}')
  return out
 def run11(self,m,r,parent,stat):
  if m==1:return p11(self,m,r,parent,stat)
  st=getattr(self,'_incremental_state',None)
  if st is None:st=State();self._incremental_state=st
  if not st.begin(m,r):
   STATS["v11_fallback"]+=1;return p11(self,m,r,parent,stat)
  STATS["v11_incremental"]+=1
  n=len(r);dt,t,y,valid=[packed(r[k]) for k in ('dt','t','y','valid')];stride=stat.shape[1];assert stat.dtype==np.float32 and stat.flags.c_contiguous;out=[]
  for mode in (0,1):
   b=packed(parent[:,5*mode+4],'i1');base=packed(np.where(parent[:,5*mode]>=0,parent[:,5*mode],parent[:,5*mode+1]>0),'i1');th=self.th[mode,m]
   s=stat[:,16*mode:16*(mode+1)];dirs=packed(s[:,3],'i1');codes=packed(s[:,12:16],'u2')
   out.extend(int(d) if b[-1]>=0 else -1 for d in s[-1,:5])
   for k in (0,1):out.append(result(lib.route11_next(st.get((mode,k),11),n,*map(ptr,(dt,t,dirs,s[:,5:])),th[10+k],stride)))
   for k in (0,1):
    out.append(result(lib.adaptive11_next(st.get((mode,k+2),12),n,*map(ptr,(dt,t,base,b,s[:,5:],s[:,7:],s[:,9:],s[:,11:],codes,y,valid)),th[12+k],th[14+k],int(k==0),stride)))
  z=np.array(out,'f8')
  if PARITY:np.testing.assert_array_equal(z,p11(self,m,r,parent,stat),err_msg=f'V11 mode month {m} n {n}')
  return z
 v10.OriginalV10.policy=run10;v11.OriginalV11.policy=run11

