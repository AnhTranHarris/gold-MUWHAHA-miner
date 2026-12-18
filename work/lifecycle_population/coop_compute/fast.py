"""Narrow exact-compute hooks; keep source-specific frozen heads and causal state."""
import ctypes as C, bisect, inspect, textwrap, types, os
from pathlib import Path
from collections import Counter
import numpy as np
STATS=Counter()
lib=C.CDLL(str(Path(__file__).with_name('native.so')))
P=C.c_void_p;I=C.c_int;L=C.c_int64
ptr=lambda x:x.ctypes.data
for name,args in [('tl_v15_geometry',[P,P,P,P,I,I,I,P,P]),('tl_v19_pack',[P,P,P]),('tl_v19_pair',[P,P,P]),('tl_v16_fused',[L,L]+[P]*10)]:
 f=getattr(lib,name);f.argtypes=args;f.restype=I
PARITY=os.getenv('TL_COOP_PARITY')=='1'
def eq(a,b):
 if isinstance(a,(tuple,list)):
  assert len(a)==len(b)
  for x,y in zip(a,b):eq(x,y)
 else:
  assert a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes(),(a.shape,b.shape,np.nanmax(np.abs(a-b)))
def compile_method(owner,name,mutate):
 orig=getattr(owner,name);f=orig.__func__;s=mutate(textwrap.dedent(inspect.getsource(f)));g=dict(f.__globals__)
 exec(compile(s,f'<coop {name}>','exec'),g);setattr(owner,name,types.MethodType(g[f.__name__],owner));return orig
def install_v15(v):
 orig=v.static;D=orig.__func__.__globals__['D']
 score_packet=None
 if os.getenv('TL_COOPERATIVE_SCORE_REUSE')=='1':
  from warm_lifecycle.cooperative_score_reuse import v15_mode,pin
  pin(v.r['predict'].__code__.co_filename,'8d20fba01b48521b1a3d742117beaa0b9e4e1262740a41a8cd6df2f3c61c98a2')
  score_packet=v15_mode
 def static(m,pop,mask,old,x,z):
  x=np.asarray(x,'f4').reshape(-1,72);z=np.asarray(z,'f4').reshape(-1,84)
  if len(x)!=1:return orig(m,pop,mask,old,x,z)
  u=np.tanh(x);w=np.tanh(z);B=np.empty((2,173),'f4');groups=np.empty((1,2),'i4')
  assert lib.tl_v15_geometry(*map(ptr,(u,w,x,z)),int(np.asarray(pop).item()),int(np.asarray(mask).item()),int(np.asarray(old).item()),ptr(B),ptr(groups))
  b=[B[s:s+1] for s in (0,1)];cx=np.column_stack([np.ones(1,'f4'),u,w]);out=[x,z,*b,cx,groups]
  a=np.zeros(1,D);a['pop']=pop;a['mask']=mask;a['pad']=old
  for mode in range(2):
   if m==1:out.append(np.zeros((1,113),'f4'));continue
   H=v.H[mode,m];packet=score_packet(b,cx,H) if score_packet is not None else None
   if packet is not None:pr,cost,raw,craw=packet
   else:
    pr=np.empty((4,1,2),'f4');cost=np.empty((1,3),'f4');raw=[];craw=[]
    for k in range(3):
     cp=cx@H[f'cost{k}'];craw.append(cp);cost[:,k]=np.clip(.026*cp[:,0]+.025*cp[:,1],-.02,.12)
    for s in (0,1):
     p=b[s]@H[f'global_{s}'];ac=b[s]@H[f'actual_{s}'];V=b[s]@H[f'perfect_{s}'];vv=np.clip(V[:,0],0,1);ww=np.clip(p[:,0],0,1);mm=np.clip(p[:,1],0,1);cash=.5+.5*np.tanh(p[:,2]);failure=np.clip(p[:,3],0,1);exclusive=np.clip(p[:,4],0,1);best=np.clip(p[:,5],0,1);a0=np.clip(ac[:,0],0,1);a1=.5+.5*np.tanh(ac[:,2])
     pr[0,:,s]=.68*ww+.17*mm+.15*cash;pr[1,:,s]=.57*ww+.18*mm+.18*cash-.04*failure+.07*exclusive;pr[2,:,s]=.55*ww+.15*mm+.12*cash+.07*a0+.04*a1+.04*vv+.03*best;pr[3,:,s]=.39*ww+.17*mm+.33*cash+.06*a1+.05*vv
     raw.append(np.column_stack([p,ac,V]))
   adj=v._tl_cohort_adjust(m,mode,a,x,z,pr[2],groups) if hasattr(v,'_tl_cohort_adjust') else v.s['adjust'](a,x,z,pr[2],v.cohort[mode,m]);out.append(np.column_stack([pr.transpose(1,0,2).reshape(1,8),cost,*raw,*craw,adj,np.tile(v.cost[mode,m][0],(1,1)),np.tile(v.cost[mode,m][1],(1,1))]))
  ans=np.column_stack(out);assert ans.shape==(1,887) and np.isfinite(ans).all()
  if PARITY:eq(ans,orig(m,pop,mask,old,x,z))
  STATS['v15_static']+=1;return ans
 v.static=static
 if hasattr(v,'teach'):
  # No copy of the entire remaining month: original teacher visits only <=90 seconds.
  compile_method(v,'teach',lambda s:s.replace('self.offer_ids[mode][k:]','(self.offer_ids[mode][u] for u in range(k,bisect.bisect_right(self.offer_dt[mode],dt+90000)))'))
def install_v18(v):
 orig=v.features;frozen=v.frozen;cache={}
 def features(x,g,dt,pop):
  if len(x)!=1:return orig(x,g,dt,pop)
  out=np.empty((1,342),'f4');out[:,:96]=x;out[:,96:336]=np.arcsinh(g[:,:240]);out[:,336:340]=(np.asarray(pop)[:,None]==np.arange(4));out[:,340]=np.sin(dt/86400000*2*np.pi);out[:,341]=np.cos(dt/86400000*2*np.pi)
  np.nan_to_num(out,copy=False,posinf=0,neginf=0);np.clip(out,-12,12,out=out)
  if PARITY:eq(out,orig(x,g,dt,pop))
  STATS['v18_features']+=1;return out
 def freeze(m,X):
  if m!=1 or len(X)!=1:return frozen(m,X)
  if 1 not in cache:cache[1]=frozen(m,X)
  out=tuple(a.copy() for a in cache[1])
  if PARITY:eq(out,frozen(m,X))
  STATS['v18_cold_frozen']+=1;return out
 v.features=features;v.frozen=freeze
def install_v19(v):
 for scope,key,matrix,phase,name,n,cast in [(v.r,'basis','A','phase','tl_v19_pack',122,True),(v.tr,'bfun','AR','PH','tl_v19_pair',294,False)]:
  orig=scope[key];g=orig.__globals__;A=g[matrix];p=g[phase];kernel=getattr(lib,name)
  def fast(x,mu,sd,orig=orig,A=A,p=p,kernel=kernel,n=n,cast=cast):
   if len(x)!=1:return orig(x,mu,sd)
   z=np.clip((x-mu)/sd,-6,6)
   if cast:z=z.astype('f4')
   u=np.tanh(z);co=np.cos(z@A+p)
   if u.dtype!=np.float32 or co.dtype!=np.float32:return orig(x,mu,sd)
   o=np.empty((1,n),'f4');assert kernel(ptr(np.ascontiguousarray(u)),ptr(np.ascontiguousarray(co)),ptr(o))
   if PARITY:eq(o,orig(x,mu,sd))
   STATS['v19_basis']+=1;return o
  scope[key]=fast
 compile_method(v,'geometry',lambda s:s.replace('np.r_[x,np.arange(4)==pop,np.sin(dt/86400000*2*np.pi),np.cos(dt/86400000*2*np.pi)].astype(\'f4\')','np.concatenate((x,np.arange(4)==pop,[np.sin(dt/86400000*2*np.pi),np.cos(dt/86400000*2*np.pi)]),dtype=\'f4\')').replace("np.r_[x0,x,x-x0].astype('f4')","np.concatenate((x0,x,x-x0),dtype='f4')"))
def install_v20(v):
 orig=v.r['pred'];basis=orig.__globals__['basis']
 def predict(x,model):
  if len(x)!=1:return orig(x,model)
  mu,sd,A,p,W=model;z=np.clip((x-mu)/sd,-5,5);u=np.tanh(z);n=x.shape[1];b=np.empty((1,1+2*n+32),'f4')
  b[:,0]=1;b[:,1:1+n]=u;b[:,1+n:33+n]=np.cos(z@A+p);b[:,33+n:]=u*u
  o=b@W
  if PARITY:eq(o,orig(x,model))
  STATS['v20_predictions']+=1;return o
 v.r['pred']=predict
 for key in ('main','passage'):
  original=getattr(v,key);cache={}
  def f(m,a,b,original=original,cache=cache,key=key):
   if m!=1:return original(m,a,b)
   k=a if key=='main' else bool(b)
   if k not in cache:cache[k]=original(m,a,b)
   o=tuple(x.copy() for x in cache[k])
   if PARITY:eq(o,original(m,a,b))
   STATS['v20_cold_'+key]+=1;return o
  setattr(v,key,f)
def install_v16(v):
 cache={}
 def fused(m,dt,t,mask,p,z,out,branch):
  if m not in cache:cache[m]=(np.ascontiguousarray([v.th[mode,m] for mode in range(2)],'f8'),np.ascontiguousarray([v.fb[mode,m] for mode in range(2)],'u1'))
  th,fb=cache[m];assert lib.tl_v16_fused(dt,t,*map(ptr,(mask,p,z,th,fb,v.slots,v.fixed,v.pc,out,branch)));STATS['v16_fused']+=1
 v._tl_fused_step=fused
 def mut(s):
  a=s.index(' for mode in range(2):');b=s.index(' self.ids[d]=',a)
  return s[:a]+" branch_scores=np.empty((2,7,2),'f4');self._tl_fused_step(m,dt,t,mask,p,z,out,branch_scores)\n"+s[b:]
 compile_method(v,'step_legacy',mut)
def install(ns):
 for k in (15,16,18,19,20):globals()[f'install_v{k}'](ns[f'v{k}'])
 from r132_native_connection import R132Runtime
 init=R132Runtime.__init__
 def wrap(self,*a,**kw):
  init(self,*a,**kw);install_v20(self.ref);STATS['v20_bound_owner']+=1
 R132Runtime.__init__=wrap
