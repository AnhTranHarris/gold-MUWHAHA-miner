"""Single resident inference and adaptive evidence service for original source callbacks."""
from pathlib import Path
import ctypes as C, numpy as np, lightgbm as lgb, os, traceback
P=C.c_void_p;I=C.c_int;L=C.c_int64;F=C.c_float;D=C.c_double
here=Path(__file__).resolve().parent
ACTIVE=None
class Resident:
 def __init__(self,check=False):
  global ACTIVE
  if ACTIVE is not None:raise RuntimeError("Duplicate resident tree owner")
  ACTIVE=self
  self.lib=C.CDLL(str(here/'bank.so'));self.check=check;self.models={};self.refs={};self.compares={};self.maxdiff={};self.errors=[];self.native_calls={};self.old=lgb.Booster.predict
  A=self.lib
  for n,args,ret in [('bank_init',[C.c_char_p],I),('bank_add',[P,I,I,I,I],I),('bank_predict',[I,P,P],I),('bank_configure',[P,P,P,P,P,F,F],I),('bank_work',[I],C.c_uint64)]:
   f=getattr(A,n);f.argtypes=args;f.restype=ret
  assert A.bank_init(os.fsencode(lgb.basic._LIB._name))
  # Every original scalar LightGBM consumer uses the same resident service.
  # Other prediction modes and multi-row offline tasks retain library semantics.
  original=self.old
  def fast(model,data,*args,**kw):
   if args or not isinstance(data,np.ndarray) or data.ndim!=2 or len(data)!=1 or data.dtype not in ('f4','f8') or any(k not in ('num_threads','start_iteration','num_iteration') for k in kw) or kw.get('num_threads',1)!=1:return original(model,data,*args,**kw)
   if model.num_model_per_iteration()!=1:return original(model,data,*args,**kw)
   z=np.ascontiguousarray(data);start=kw.get('start_iteration',0);n=kw.get('num_iteration',None);n=(model.best_iteration if model.best_iteration>0 and start==0 else -1) if n is None else n
   idx=self.id(model,z.dtype,start,n);out=np.empty(1,'f8');assert A.bank_predict(idx,z.ctypes.data,out.ctypes.data)
   if self.check:
    ref=original(model,data,**kw);self.compare('tree',ref,out,0,0)
   return out
  lgb.Booster.predict=fast
 def id(self,model,dtype,start=0,n=-1):
  dtype=np.dtype(dtype);k=(int(model._handle.value),dtype.str,start,n)
  if k not in self.models:
   z=self.lib.bank_add(model._handle,0 if dtype.itemsize==4 else 1,model.num_feature(),start,n);assert z>=0
   self.models[k]=z;self.refs[k]=model
  return self.models[k]
 def compare(self,name,a,b,atol=3e-6,rtol=2e-5):
  a=np.asarray(a);b=np.asarray(b);self.compares[name]=self.compares.get(name,0)+a.size
  if a.size:
   d=np.abs(a-b);self.maxdiff[name]=max(self.maxdiff.get(name,0),float(np.nanmax(d)) if np.isfinite(d).any() else 0.)
  np.testing.assert_allclose(a,b,rtol=rtol,atol=atol,equal_nan=True,err_msg=name)
 def direct(self,ns,name,ty,symbol,width,dtype):
  f=ty((symbol,self.lib));ref=ns[name]
  if not self.check:ns[name]=f;return
  @ty
  def qc(*args):
   try:
    if name=='r1label':
     a=np.empty(24,'f4');meta=np.empty(2,'i4')
     assert ref(*args[:-2],a.ctypes.data,meta.ctypes.data);assert f(*args)
     np.testing.assert_array_equal(meta,np.ctypeslib.as_array((I*2).from_address(args[-1])))
     self.compare(name,a,np.ctypeslib.as_array((F*24).from_address(args[-2])),0,0)
    else:
     a=np.empty(width,dtype);assert ref(*args[:-1],a.ctypes.data);assert f(*args)
     self.compare(name,a,np.ctypeslib.as_array((F*width).from_address(args[-1])),atol=3e-6)
    return 1
   except BaseException as e:self.errors.append(str(e));print(name,e,flush=True);return 0
  ns[name]=qc
 def install(self,ns):
  heads=np.array([self.id(m,'f4') for name in ('models','r2models','r3models') for row in ns[name] for m in row],'i4')
  w=np.array([ns['weight'],ns['r2weight'],ns['r3weight']],'f4')
  sc=ns['scan'];sc2=ns['scan2'];cal=ns['calibration']
  ptr=lambda f:C.cast(f,P)
  assert self.lib.bank_configure(ptr(sc.aovl_r1_feature),ptr(sc2.aovl_r2_feature),ptr(sc.aovl_r1_label),heads.ctypes.data,w.ctypes.data,cal['w'],cal['economic'])
  for name,ty,sym,width in [('r1','R','bank_r1',134),('r2','R','bank_r2',234),('r3','RF','bank_r3',6),('r1label','RL','bank_r1label',24)]:self.direct(ns,name,ns[ty],sym,width,'f4')
  # The finite R4 owner is validated by a separate direct-sum oracle, not the old infinite-tail policy.
  ns['memory_cb']=ns['MF'](('bank_r4_score',self.lib))
 def receipt(self):
  if hasattr(self,'native_early_source'):
   import json
   print("NATIVE_EARLY_SOURCE_RECEIPT",json.dumps(self.native_early_source.receipt()),flush=True)
  if hasattr(self,'native_late_source'):
   import json
   print('NATIVE_LATE_SOURCE',json.dumps(self.native_late_source.receipt()),flush=True)
  if hasattr(self,'native_score_graph'):
   import json
   print('NATIVE_SCORE_GRAPH',json.dumps(self.native_score_graph.receipt()),flush=True)
  if hasattr(self,'v5_window'):
   W,h=self.v5_window;names=('resident','peak','expired','stale','accepted','delivered','impulse_bytes','prior_quote_reads','aggregate_cells_saved')
   self.compact['finite']={name:{key:W.v5_window_stat(h,k,i) for i,key in enumerate(names)} for k,name in enumerate(('likelihood','local_economic'))}
   W.v5_window_free(h);del self.v5_window
  return dict(models=len(self.models),native_predictions=self.lib.bank_work(0),reused_predictions=self.lib.bank_work(1),r4_frozen_score_calls=self.lib.bank_work(2),r4_historical_rewinds=0,comparisons=self.compares,max_abs=self.maxdiff,errors=self.errors,compact_v5=getattr(self,'compact',{}),dense_calls=[self.dense.dense_work(i) for i in range(3)] if hasattr(self,"dense") else [])
 def install_evidence(self,ns):
  # One strictly chronological source-owned delta, two distinct adaptive books.
  D=here.parent/'source_heads'
  W=C.CDLL(str(D/'v5_window.so'))
  for name,args,ret in [('new',[],P),('free',[P],None),('observe',[P,I,L,L,I,P,P,I],I),('read',[P,I,L,I,P,P],I),('stat',[P,I,I],C.c_size_t),('begin',[P,I,L,L,L],I),('seal',[P,I,L,L],I),('preview',[P,I,L,L,I,P,P],I)]:
   f=getattr(W,'v5_window_'+name);f.argtypes=args;f.restype=ret
  h=W.v5_window_new();assert h
  self.v5_window=(W,h)
  ptr=lambda a:a.ctypes.data;v5=ns['v5'];lc=ns['lc'];v5online=v5.score.__globals__['online'];lconline=lc.online
  arr=ns['arr'];self.compact=dict(v5_teachers=0,local_teachers=0,raw_doubles_avoided=0,local_recomputations=0,rewinds=0,delta_peak=0)
  audit=os.getenv('TL_FUSION_CHECK')=='1'
  if audit:
   import sys
   sys.path.insert(0,str(D))
   from window_reference import Reference
   oracle=[Reference(0),Reference(1)];previous=[None,None]
   from copy import deepcopy
  else:oracle=None
  def packet(n,m,r,y,width):
   header=arr(m,'i8',2+3*n);prev=int(header[0]);prior=int(header[1]);assert 0<=prior<=n
   return prev,prior,header[2:].reshape(n,3),arr(r,'f8',n*width).reshape(n,width) if n else np.empty((0,width),'f8'),arr(y,'i4',n*12).reshape(n,12) if n else np.empty((0,12),'i4')
  def read(type,d,dt,mode,p,grp):
   p=np.ascontiguousarray(p,'f8');ans=np.empty(1 if type==0 else 4,'f8')
   if mode==2:assert W.v5_window_preview(h,type,d,dt,int(grp),ptr(p),ptr(ans))
   else:assert W.v5_window_read(h,type,dt,int(grp),ptr(p),ptr(ans))
   if oracle is not None:
    ref=previous[type] if mode==2 else oracle[type]
    np.testing.assert_allclose(ans,ref.read(dt,int(grp),p),atol=1e-11,rtol=1e-11)
    self.compact['finite_read_checks']=self.compact.get('finite_read_checks',0)+1
   return ans
  def add(type,dt,origin,g,p,y,valid):
   p=np.ascontiguousarray(p,'f8');y=np.ascontiguousarray(y,'f8')
   assert W.v5_window_observe(h,type,dt,origin,int(g),ptr(p),ptr(y),int(valid))
   if oracle is not None:oracle[type].add(dt,origin,int(g),p,y,valid)
  def delivery(type,d,dt,prev,prior,n,meta,pred,yy,valid):
   mode=W.v5_window_begin(h,type,d,dt,prev);assert mode in (1,2,3)
   if mode!=1:
    assert n==0,'revisited quote may not receive new teachers'
    return mode
   kgroup=19 if type==0 else 0
   for k in range(prior):
    assert int(meta[k,1])+32000<=prev
    add(type,prev,int(meta[k,1]),int(pred[k,kgroup]),pred[k,:19] if type==0 else pred[k,1:5],yy[k],valid[k])
   if oracle is not None:
    oracle[type].advance(prev);previous[type]=deepcopy(oracle[type])
   assert W.v5_window_seal(h,type,d,dt)
   for k in range(prior,n):
    assert int(meta[k,1])+32000<=dt
    add(type,dt,int(meta[k,1]),int(pred[k,kgroup]),pred[k,:19] if type==0 else pred[k,1:5],yy[k],valid[k])
   self.compact['v5_teachers' if type==0 else 'local_teachers']+=n
   if type==1:self.compact['raw_doubles_avoided']+=215*n
   return mode
  @ns['V5CB']
  def v5call(dt,d,x,seq,v,n,m,r,y,out):
   try:
    prev,prior,meta,predictors,label=packet(n,m,r,y,20);self.compact['delta_peak']=max(self.compact['delta_peak'],n)
    yy=label[:,:10].reshape(-1,2,5);valid=label[:,11].astype(bool)&(meta[:,1]-meta[:,0]<=2000)&((yy[:,:,1]>0).sum(1)==1)
    mode=delivery(0,d,dt,prev,prior,n,meta,predictors,(yy[:,1,1]>0).reshape(-1,1),valid)
    xx=arr(x,'f4',234).reshape(1,234);ss=arr(seq,'f4',210).reshape(1,210);X,current=v5.raw(xx,ss,arr(v,'f4',329).reshape(1,329),[dt])
    v5.score.__globals__['online']=lambda pr,t,dt0,valid,ex,truth,group:read(0,d,dt,mode,pr[0],group[0])
    try:a=v5.authority(X,current,np.array([[dt,dt,d+1]],'i8'),np.zeros((1,2,5),'i4'),np.zeros((1,2),bool))[0]
    finally:v5.score.__globals__['online']=v5online
    arr(out,'f8',492)[:]=a;return 1
   except BaseException as e:self.errors.append(str(e));print('v5 delta resident',traceback.format_exc(),flush=True);return 0
  @ns['LCB']
  def localcall(dt,d,raw,seq,n,m,r,s,y,out):
   try:
    prev,prior,meta,ss,label=packet(n,m,s,y,5)
    yy=lc.targets(label[:,:10].reshape(-1,2,5)) if n else np.empty((0,4),'f8')
    valid=label[:,11].astype(bool)&(meta[:,1]-meta[:,0]<=2000)
    mode=delivery(1,d,dt,prev,prior,n,meta,ss,yy,valid)
    x=arr(raw,'f8',30).reshape(1,30);z=arr(seq,'f8',210).reshape(1,210)
    lc.online=lambda pred,t,dt0,valid,truth,grp:read(1,d,dt,mode,pred[0],grp[0]).reshape(1,4)
    try:a=lc.calculate(x,z,np.array([[dt,dt,d+1]],'i8'),np.zeros((1,2,5),'i4'),np.zeros((1,2),bool))[0]
    finally:lc.online=lconline
    arr(out,'f8',129)[:]=a;return 1
   except BaseException as e:self.errors.append(str(e));print('local delta resident',traceback.format_exc(),flush=True);return 0
  ns['v5_cb']=v5call;ns['lc_cb']=localcall
 def install_dense(self,ns):
  self.dense=A=C.CDLL(str(here/'dense.so'))
  A.dense_add.argtypes=[I,I,I,I,P,I];A.dense_add.restype=I
  A.dense_work.argtypes=[I];A.dense_work.restype=C.c_uint64
  def put(v,m,md,slot,x):
   x=np.ascontiguousarray(x,'f4');assert A.dense_add(v,m,md,slot,x.ctypes.data,x.size)
  for v,width in ((13,264),(14,417),(15,887)):
   ob=ns[f'v{v}']
   for (md,m),H in ob.H.items():
    for s in range(2):
     if v==13:
      for i,key in enumerate(('global_w','local','actual','virtual','neighbor','coverage')):put(v,m,md,7*s+i,H[f'{s}_{key}'])
      put(v,m,md,7*s+6,ob.L[md,m][str(s)])
     if v==14:
      for i,key in enumerate(('global','actual','virtual')):put(v,m,md,3*s+i,H[f'{s}_{key}'])
     if v==15:
      for i,key in enumerate(('global','actual','perfect')):put(v,m,md,3*s+i,H[f'{key}_{s}'])
    if v==14:put(v,m,md,6,H['shadow'])
    if v==15:
     for i in range(3):put(v,m,md,6+i,H[f'cost{i}'])
     for i in range(2):put(v,m,md,9+i,ob.cost[md,m][i])
     d=np.sum(ob.cohort[md,m][-3:],axis=0);adj=[]
     for s in range(2):
      n,w,c,nv,vi,vg=d[s].T;p0=(w.sum()+1)/(n.sum()+2);c0=c.sum()/max(1,n.sum());v0=vi.sum()/max(1,nv.sum());a0=(w+250*p0)/(n+250)-p0;a1=(c+250*c0)/(n+250)-c0;b=(vi+500*v0)/(nv+500)-v0;adj.append(np.clip(.12*a0+.04*np.tanh(a1)+.06*b,-.045,.045))
     put(v,m,md,11,adj)
   name=f'v{v}_cb';ty=ns[f'V{v}CB'];f=ty((f'dense{v}',A));ref=ns[name]
   if not self.check:ns[name]=f;continue
   def wrap(v,width,ty,f,ref):
    @ty
    def qc(*args):
     try:
      result=np.empty(width,'f8');assert ref(*args[:-1],result.ctypes.data);assert f(*args)
      self.compare(f'V{v}',result,np.ctypeslib.as_array((D*width).from_address(args[-1])),atol=3e-6,rtol=2e-5)
      return 1
     except BaseException as e:self.errors.append(str(e));print(f'V{v}',e,flush=True);return 0
    return qc
   ns[name]=wrap(v,width,ty,f,ref)
