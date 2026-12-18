"""Keep exact source arithmetic; remove repeat allocation/immutable calibration packing."""
import ctypes as C,inspect,textwrap,types,os
from pathlib import Path
from collections import Counter
import numpy as np
STATS=Counter()
PARITY=os.getenv('TL_HOTPATH_PARITY')=='1'
lib=C.CDLL(str(Path(__file__).with_name('packing.so')))
lib.tl_v14_pack.argtypes=[C.c_void_p,C.c_int,C.c_int,C.c_void_p];lib.tl_v14_pack.restype=C.c_int
def eq(a,b):assert a.shape==b.shape and a.dtype==b.dtype and a.tobytes()==b.tobytes(),(a.shape,b.shape)
def install_v14(v):
 old=v.static;f=old.__func__;src=textwrap.dedent(inspect.getsource(f));target="z=[self.r['basis'](x,mask,s) for s in (0,1)];cx=np.column_stack([np.ones(n,'f4'),np.tanh(x)])"
 assert src.count(target)==1
 src=src.replace(target,"z,cx=pack(self,x,mask,n)")
 def pack(self,x,mask,n):
  if n!=1:return [self.r['basis'](x,mask,s) for s in (0,1)],np.column_stack([np.ones(n,'f4'),np.tanh(x)])
  u=np.ascontiguousarray(np.tanh(x),'f4');z=[]
  for s in (0,1):
   b=np.empty((1,103),'f4');assert lib.tl_v14_pack(u.ctypes.data,int(mask[0]),s,b.ctypes.data);z.append(b)
  cx=np.empty((1,73),'f4');cx[:,0]=1;cx[:,1:]=u
  STATS['v14_pack']+=1;return z,cx
 g=dict(f.__globals__,pack=pack);exec(compile(src,'<hotpath V14 static>','exec'),g);fast=types.MethodType(g['static'],v)
 def static(*a,**kw):
  z=fast(*a,**kw)
  if PARITY:eq(z,old(*a,**kw))
  return z
 v.static=static
def cache_target_labels(v,version):
 f=v.targets.__func__;s=textwrap.dedent(inspect.getsource(f))
 if version==14:
  mark=' for s in range(2):';assert s.count(mark)>=1
  s=s.replace(mark," L=[self.r['labels'](a,s)[0] for s in range(2)]\n"+mark,1)
  # Replace only downstream occurrences; keep original label function in L.
  s=s.replace("v[j+1:j+7]=self.r['labels'](a,s)[0]","v[j+1:j+7]=L[s]").replace("self.r['labels'](a,side)[0,:3]","L[side][:3]")
 else:
  mark=' for s in range(2):';assert s.count(mark)>=1
  s=s.replace(mark," L=[self.r['labels'](a,ix,s)[0] for s in range(2)]\n"+mark,1)
  s=s.replace("v[j+1:j+8]=self.r['labels'](a,ix,s)[0]","v[j+1:j+8]=L[s]").replace("self.r['labels'](a,ix,side)[0,:3]","L[side][:3]")
 g=dict(f.__globals__);exec(compile(s,f'<hotpath V{version} targets>','exec'),g);old=v.targets;fast=types.MethodType(g['targets'],v)
 def targets(*a,**kw):
  z=fast(*a,**kw)
  if PARITY:eq(z,old(*a,**kw))
  STATS[f'v{version}_labels']+=1;return z
 v.targets=targets
def install_stage(owner):
 f=owner.stage.__func__;g=f.__globals__;route=g.get('tl_route')
 name=type(owner).__name__
 if name=='OriginalV19':
  import stage_exact as se
  cv=inspect.getclosurevars(route).nonlocals;main,pair=cv['main'],cv['pair']
  tables={}
  for m in range(1,10):
   delay=np.empty((2,2,2),'f8');present=np.empty((2,2),'i4')
   for mode in (0,1):
    for j in (1,2):
     d=owner.delay.get((m,mode,j));present[mode,j-1]=d is not None;delay[mode,j-1]=np.inf if d is None else d
   tables[m]=delay,present
  def packed(self,m,k,p,sc,ps,gate):
   delay,present=tables[m];o=np.empty(48,'i4');pr=np.empty(48,'f4');ptr=se.ptr
   assert se.lib.tl_v19_route(m,k,ptr(p,'i4',(2,)),ptr(sc,'f4',(6,2)),ptr(ps,'f4',(2,2)),ptr(gate,'f4',(2,2,2,2)),main[m].ctypes.data,pair[m].ctypes.data,delay.ctypes.data,present.ctypes.data,o.ctypes.data,pr.ctypes.data)
   if PARITY:
    a,b=route(self,m,k,p,sc,ps,gate);eq(a,o);eq(b,pr)
   else:se.STATS['v19_native']+=1
   STATS['v19_calibration']+=1
   return o,pr
  g['tl_route']=packed
 elif name=='OriginalV20':
  # Recreate the exact already-qualified stage before altering its raw packet
  # assembly; use original native router closure and dynamically bound heads.
  src=textwrap.dedent(inspect.getsource(type(owner).stage))
  begin=src.index(';o=np.full(40');end=src.index(' a=np.r_[x,reg',begin)
  src=src[:begin]+'\n o,pr=tl_route(self,m,k,d,origin,decision,dt,p,sc,full,gate,ps,ds,state)\n'+src[end:]
  src=src.replace("np.r_[x,reg,raw,head.ravel(),sc.ravel(),full,gate.ravel(),px,p_raw,ph.ravel(),ps.ravel(),pd.ravel(),ds.ravel(),state].astype('f8')","np.concatenate((x,reg,raw,head.ravel(),sc.ravel(),full,gate.ravel(),px,p_raw,ph.ravel(),ps.ravel(),pd.ravel(),ds.ravel(),state),dtype='f8')")
  assert src.count("np.r_[x,reg].astype('f4')")==1 and src.count("np.r_[px,reg].astype('f4')")==1
  src=src.replace("np.r_[x,reg].astype('f4')","np.concatenate((x,reg),dtype='f4')").replace("np.r_[px,reg].astype('f4')","np.concatenate((px,reg),dtype='f4')")
  scope=dict(g);exec(compile(src,'<hotpath V20 stage>','exec'),scope);owner.stage=types.MethodType(scope['stage'],owner)
def install(ns):
 install_v14(ns['v14']);cache_target_labels(ns['v14'],14);cache_target_labels(ns['v15'],15);install_stage(ns['v19']);install_stage(ns['v20'])
 from r132_native_connection import R132Runtime
 init=R132Runtime.__init__
 def wrapped(self,*a,**kw):init(self,*a,**kw);install_stage(self.ref);STATS['v20_bound']+=1
 R132Runtime.__init__=wrapped
