"""Source-qualified singleton mathematical reuse. All old model heads remain."""
import ctypes as C,hashlib,inspect,os,textwrap,types,ast
from pathlib import Path
from collections import Counter,OrderedDict
import numpy as np
STATS=Counter();THREADS={}
VERIFY=os.getenv('TL_MATH_VERIFY')=='1'
P=C.c_void_p;I=C.c_int
LIB=C.CDLL(str(Path(__file__).with_name('_specialist_math.so')))
CLUSTER=LIB.tl_local_cluster;CLUSTER.argtypes=[P,P,P,I,I,C.c_double,P];CLUSTER.restype=I
def ptr(x):return x.ctypes.data
def pin(p,h):
 if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h:raise RuntimeError('Unqualified mathematical source '+str(p))
def eq(a,b,name):
 if a.dtype!=b.dtype or a.shape!=b.shape or a.tobytes()!=b.tobytes():
  raise AssertionError(name+' exact output mismatch: '+str((a.shape,b.shape)))
def one(s,a,b):
 if s.count(a)!=1:raise RuntimeError(('nonunique math hook',a,s.count(a)))
 return s.replace(a,b,1)
def install_local(owner,compact):
 from local_transport import CompactLocal
 assert type(compact) is CompactLocal and compact.owner is owner and not compact.recent
 source=Path(inspect.getfile(type(owner)));pin(source,'b2e68e7c45c20e5e388c747eabdfd2e47acc1fbd9ff85254440b211985168c01')
 pin(source.parent/'original_v5/local_authority.py','fd3b76ca24085bd71f1d93e6385a07c55251fd029809cc206278a972f658d199')
 pin(inspect.getfile(CompactLocal),'9451ea231c4c5a12ebdb3de7ae97cda4da34196fd9ee8cb2326255c311c1281f')
 old=owner.calculate
 centers=owner.groups.cluster_centers_
 qualified=(centers.dtype==np.float64 and centers.shape==(32,105) and np.isfinite(centers).all())
 if qualified:
  fixed=np.ascontiguousarray(centers.copy());fixed.flags.writeable=False
  norms=np.ascontiguousarray((fixed*fixed).sum(1));norms.flags.writeable=False
  M=float(np.abs(fixed).max());nf=fixed.shape[1]
  # All normalized input coordinates are clipped to [-5,5]; the conservative
  # absolute bound covers multiplication/summation and subtraction in either
  # squared-distance implementation, including alternative BLAS reduction order.
  bound=64*np.finfo('f8').eps*(nf+4)*nf*(M*M+10*M+25)
 def group(X):
  if qualified and X.dtype==np.float64 and X.shape==(1,105) and owner.groups.cluster_centers_ is centers:
   x=np.ascontiguousarray(X);margin=C.c_double()
   j=CLUSTER(ptr(x),ptr(fixed),ptr(norms),nf,len(fixed),bound,C.byref(margin))
   if j>=0:
    g=np.array([j],'i4')
    if VERIFY:eq(g,owner.groups.predict(X),'local certified cluster');STATS['local_cluster_verified']+=1
    STATS['local_cluster_certified']+=1
    return g
  STATS['local_cluster_original']+=1
  return owner.groups.predict(X)
 def calculate(raw,seq,meta,y):
  assert raw.shape==(1,30) and seq.shape==(1,210) and meta.shape==(1,3)
  a=dict(ps=raw[:,:5],base=raw[:,5],opp=raw[:,6:8],diff=raw[:,8:21],context=raw[:,21:29],t=meta[:,1],dt=meta[:,0],y=y,v=np.zeros((1,2),bool))
  b=owner.basis(a)
  X=np.column_stack((np.ones(1),np.clip(owner.sc.transform(np.column_stack((b,a['context'],seq[:,owner.seqcols]))),-5,5)))
  g=group(X[:,1:]);j=int(g[0]);assert 0<=j<32
  globalp=X@owner.w
  # Preserve the exact original selected cluster's sliced BLAS operation.
  # The other 31 masked products have no rows and cannot contribute.
  p=np.empty((1,4));i=g==j;p[i]=X[i]@owner.local[j]
  valid=a['v'][:,1]&(a['t']-a['dt']<=2000)
  p2=owner.online(p,a['t'],a['dt'],valid,owner.targets(y),g)
  prob=owner.au['fit']['Static_fusion'].predict_proba(np.clip(owner.au['scaler'].transform(b),-6,6))[:,1]
  s0=(a['base']>.5).astype(int);opp=a['opp'][np.arange(1),s0]
  def delta(p):return .65*(p[:,2]-p[:,0])+.35*(p[:,3]-p[:,1])
  d=delta(p);d2=delta(p2);dg=delta(globalp)
  ss=(s0,(dg>0).astype(int),(d>0).astype(int),(d2>0).astype(int),((d2+.35*(prob-.5))>0).astype(int))
  out=np.ascontiguousarray(np.column_stack((X,g,globalp,p,p2,*ss,opp,*[opp>=t for t in owner.th.values()])),dtype='f8')
  assert out.shape==(1,129) and np.isfinite(out).all()
  if VERIFY:
   eq(out,old(raw,seq,meta,y,a['v']),'local 129-field static row')
   ref=owner.au['fit']['Static_fusion'].predict_proba(np.clip(owner.au['scaler'].transform(owner.basis(a)),-6,6))[:,1]
   eq(prob,ref,'local static probability');STATS['local_verified']+=1
  STATS['local_static_rows']+=1;STATS['local_empty_products_avoided']+=31;STATS['local_basis_avoided']+=1
  return out[0].copy(),prob[0]
 def row(self,r,s,m,y):
  key=(int(m[0,0]),r[0].tobytes(),s[0].tobytes())
  cached=self.recent.get(key)
  if cached is None:
   cached=calculate(r,s,m,y);self.recent[key]=cached;self.stats['frozen_evaluations']+=1
   if len(self.recent)>16:self.recent.popitem(last=False)
  else:self.recent.move_to_end(key)
  z,prob=cached;self._tl_last_probability=prob
  return z
 # Python special-method lookup happens on the class, so use a narrow class
 # replacement of the pinned __call__, only for this exact owner instance.
 original=CompactLocal.__call__;s=textwrap.dedent(inspect.getsource(original))
 # discover indentation from source lines, not from assumptions on dedent.
 lines=s.splitlines(True);lo=next(i for i,l in enumerate(lines) if l.strip()=='r=raw_last');hi=next(i for i,l in enumerate(lines) if l.lstrip().startswith('out[122]='))
 assert hi-lo==3
 indent=lines[lo][:len(lines[lo])-len(lines[lo].lstrip())]
 lines[lo:hi]=[indent+'prob=self._tl_last_probability\n',indent+"STATS['local_fusion_reuses']+=1\n"]
 env=dict(original.__globals__,STATS=STATS)
 exec(compile(''.join(lines),'<WU12 Local exact reuse>','exec'),env)
 class ExactLocal(CompactLocal):pass
 ExactLocal.__call__=env['__call__'];ExactLocal.row=row
 compact.__class__=ExactLocal
def install_v21(v,direct=False):
 source=Path(inspect.getfile(type(v)));pin(source,'327df708bab90417fead8c213f0da41f31d68baf4e62618653dc84fd3b196219')
 pin(source.parent/'original_v21/research.py','5648bb3abca3f298b2cf2b241084e028d9faefbc2ef877aa8c1cd71b400d11df')
 pin(source.parent/'original_v21/renewal_research.py','49c419515b9400099906ffa3a7023410c453c17708ae67fc80043c59f84744aa')
 # The existing WU10 frozen forest kernel already runs natively. Leave that
 # exact original implementation connected; do not rewrite it a second time.
 oldmix=v.r['mix_pred'];norms={}
 mix_assets={id(o):o for bank in v.bank.values() for o in bank[:2]}
 def mix(x,obj):
  if id(obj) not in mix_assets or len(x)!=1 or x.dtype!=np.float32:return oldmix(x,obj)
  mu,sd,c,tab=obj;key=id(obj)
  if key not in norms:norms[key]=(c*c).sum(1)
  u=np.clip((x-mu)/sd,-5,5);dist=(u*u).sum(1)[:,None]+norms[key]-2*u@c.T
  ind=np.argpartition(dist,3,axis=1)[:,:4];d=np.take_along_axis(dist,ind,axis=1);w=np.exp(-(d-d.min(1)[:,None])/max(2,x.shape[1]*.12));w/=w.sum(1)[:,None];out=(tab[ind]*w[:,:,None]).sum(1)
  if VERIFY:eq(out,oldmix(x,obj),'V21 mixture');STATS['v21_mix_verified']+=1
  STATS['v21_mix_calls']+=1;STATS['v21_center_norm_rows_reused']+=len(c)
  return out
 v.r['mix_pred']=mix
 # Preserve the qualified Speed9 stage adaptation, including any inherited
 # precomputed mean. Extract original source, reconstruct exact active code.
 active=v.stage.__func__;node=next(z for z in ast.parse(source.read_text()).body if isinstance(z,ast.ClassDef) and z.name=='OriginalV21')
 method=next(z for z in node.body if isinstance(z,ast.FunctionDef) and z.name=='stage')
 s=textwrap.dedent(''.join(source.read_text().splitlines(True)[method.lineno-1:method.end_lineno]))
 mean_expr='self._tl_mean[m][state]' if hasattr(v,'_tl_mean') else 'tab[:,state].mean(0)'
 s=one(s,'tab.mean(0)[state]',mean_expr)
 s=one(s,"np.r_[du,reg,morph,basis,pred.ravel(),sc.ravel(),dist.ravel(),a.ravel(),state,gates].astype('f8')","np.concatenate((du,reg,morph,basis,pred.ravel(),sc.ravel(),dist.ravel(),a.ravel(),np.array([state]),gates),dtype='f8')")
 def compile_stage(s,**extra):
  env=dict(active.__globals__,**extra);exec(compile(s,'<WU12 exact V21 stage>','exec'),env);return env['stage']
 check=compile_stage(s).__code__
 if (check.co_code,check.co_consts,check.co_names)!=(active.__code__.co_code,active.__code__.co_consts,active.__code__.co_names):
  STATS['v21_stage_guard_fallback']+=1;return
 renewal={}
 def packet(m,state):
  tab=v.tab[m]
  if m not in renewal:
   # Frozen table, same two-book mean at every state, exact elementwise scores.
   mean=tab.mean(0);dist=np.stack([tab[0],tab[1],mean],axis=1)
   score=v.rr['scores'](dist.reshape(-1,14)).reshape(len(mean),3,2)
   renewal[m]=(dist,score)
  d,a=renewal[m][0][state],renewal[m][1][state]
  if VERIFY:
   ref=np.stack([tab[0,state],tab[1,state],tab[:,state].mean(0)])
   eq(d,ref,'V21 renewal distribution');eq(a,v.rr['scores'](ref),'V21 renewal scores');STATS['v21_renewal_verified']+=1
  STATS['v21_renewal_reuses']+=1
  return d,a
 def cal(bank):
  return {key:{name:df.loc[name].to_numpy() for name in (df.df.index if hasattr(df,'df') else df.index)} for key,df in bank.items()}
 main=cal(v.c);renew=cal(v.rc)
 s=one(s,'tab=self.tab[m];dist=np.stack([tab[0,state],tab[1,state],'+mean_expr+']);a=self.rr[\'scores\'](dist);','dist,a=tl_packet(m,state);')
 s=one(s,'c=self.c[m,mode];rc=self.rc[m,mode]','c=tl_main[m,mode];rc=tl_renew[m,mode]')
 import re
 s=re.sub(r"(r?c)\.loc\[name\]\.to_numpy\(\)",r"\1[name]",s)
 s=re.sub(r"(r?c)\.loc\['([^']+)','buy'\]",r"\1['\2'][0]",s)
 assert '.loc[' not in s
 s=one(s,"def corr(score,th):return int(self.correct(np.array([pa],'i1'),score[None,:],th)[0])",
       "def corr(score,th):\n    d=score[0]-score[1]\n    return 0 if pa==1 and d>th[0] else 1 if pa==0 and -d>th[1] else pa")
 if direct:
  # Same native receiver arrays, original f8 assembly order. No change to
  # renewal/forest/mixture predictions or role ownership. Unbound calls use
  # original fresh output allocations.
  s=one(s,"o=np.full(38,-1,'i4');pr=np.ones(38,'f4')",
       "_dest=getattr(self,'_tl_packet_dest',None);o=np.full(38,-1,'i4') if _dest is None else _dest[1];o.fill(-1);pr=np.ones(38,'f4') if _dest is None else _dest[2];pr.fill(1)")
  z="np.concatenate((du,reg,morph,basis,pred.ravel(),sc.ravel(),dist.ravel(),a.ravel(),np.array([state]),gates),dtype='f8')"
  s=one(s,z,"("+z+" if _dest is None else np.concatenate((du,reg,morph,basis,pred.ravel(),sc.ravel(),dist.ravel(),a.ravel(),np.array([state]),gates),out=_dest[0]))")
 fast=types.MethodType(compile_stage(s,tl_packet=packet,tl_main=main,tl_renew=renew),v)
 if VERIFY:
  import copy
  # Independent mutable wait state, original stage logic and unmodified head
  # methods. Mixtures have independent checks; the inherited native forest is unchanged.
  oracle=copy.copy(v);oracle.wait=copy.deepcopy(v.wait)
  oracle.r=dict(v.r,mix_pred=oldmix)
  def stage(*args,**kwargs):
   got=fast(*args,**kwargs);ref=active(oracle,*args,**kwargs)
   for x,y in zip(got,ref):eq(x,y,'V21 stage')
   assert v.wait==oracle.wait;STATS['v21_stage_verified']+=1
   return got
  v.stage=stage
 else:v.stage=fast
def install(ns,compact):
 from threadpoolctl import threadpool_info
 THREADS['at_install']=[dict(api=x['internal_api'],threads=x['num_threads']) for x in threadpool_info()]
 if os.getenv('TL_MATH_LOCAL')=='1':install_local(ns['lc'],compact)
 if os.getenv('TL_MATH_V21')=='1':install_v21(ns['v21'])
 if os.getenv('TL_MATH_V18')=='1':
  # Prior qualified V18 native mathematical packet was not attached to the
  # WU08 warm path. Reconnect only that exact source-pinned original kernel.
  from native_cooperative_packets import fast
  fast.PARITY=VERIFY
  fast.install_v18(ns['v18'])
def receipt():
 m=dict(STATS)
 from threadpoolctl import threadpool_info
 m['threadpools']=dict(THREADS,at_receipt=[dict(api=x['internal_api'],threads=x['num_threads']) for x in threadpool_info()])
 if os.getenv('TL_MATH_V18')=='1':
  from native_cooperative_packets.fast import receipt as v18
  m['v18']=v18()
 return m
