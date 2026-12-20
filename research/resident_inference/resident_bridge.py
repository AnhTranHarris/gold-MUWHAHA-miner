"""Single resident inference and adaptive evidence service for original source callbacks."""
from pathlib import Path
import ctypes as C, numpy as np, lightgbm as lgb, os
P=C.c_void_p;I=C.c_int;L=C.c_int64;F=C.c_float;D=C.c_double
here=Path(__file__).resolve().parent
class Resident:
 def __init__(self,check=False):
  self.lib=C.CDLL(str(here/'bank.so'));self.check=check;self.models={};self.refs={};self.compares={};self.maxdiff={};self.errors=[];self.native_calls={};self.old=lgb.Booster.predict
  A=self.lib
  for n,args,ret in [('bank_init',[C.c_char_p],I),('bank_add',[P,I,I,I,I],I),('bank_predict',[I,P,P],I),('bank_configure',[P,P,P,P,P,F,F],I),('bank_work',[I],C.c_uint64),('evidence_size',[I],I),('evidence_shrink',[I,I],I),('evidence_add',[I,I,P,P,I],I),('evidence_read',[I,I,P,P],I)]:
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
    if name=='memory_cb' and args[3]>256:return f(*args)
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
  for name,ty,sym,width in [('r1','R','bank_r1',134),('r2','R','bank_r2',234),('r3','RF','bank_r3',6),('r1label','RL','bank_r1label',24),('memory_cb','MF','bank_memory',8)]:self.direct(ns,name,ns[ty],sym,width,'f4')
 def receipt(self):
  return dict(models=len(self.models),native_predictions=self.lib.bank_work(0),reused_predictions=self.lib.bank_work(1),r4_maturity_updates=self.lib.bank_work(2),r4_rewinds=self.lib.bank_work(3),comparisons=self.compares,max_abs=self.maxdiff,errors=self.errors,dense_calls=[self.dense.dense_work(i) for i in range(3)] if hasattr(self,"dense") else [])
 def install_evidence(self,ns):
  from collections import OrderedDict
  A=self.lib
  ptr=lambda a:a.ctypes.data
  v5=ns['v5'];lc=ns['lc'];v5online=v5.score.__globals__['online'];lconline=lc.online
  expert_w=np.array([e.coef_[0,0] for e in v5.au['experts']]);expert_b=np.array([e.intercept_[0] for e in v5.au['experts']])
  cache=OrderedDict()
  arr=ns['arr']
  ref5=ns['v5_cb'];refl=ns['lc_cb']
  def packet(n,m,r,y):
   z=min(n,256);return (n-z,arr(m,'i8',z*3).reshape(z,3) if z else np.empty((0,3),'i8'),arr(r,'f8',z*30).reshape(z,30) if z else np.empty((0,30),'f8'),arr(y,'i4',z*12).reshape(z,12) if z else np.empty((0,12),'i4'))
  def first(type,n,base):
   old=A.evidence_size(type)
   if old>n:
    assert A.evidence_shrink(type,n)
    old=A.evidence_size(type)
   assert base<=old<=n,(type,n,base,old)
   return old-base
  def read(type,p,grp):
   p=np.ascontiguousarray(p,'f8');ans=np.empty(1 if type==0 else 4,'f8')
   assert A.evidence_read(type,int(grp),ptr(p),ptr(ans));return ans
  def add(type,g,p,y,valid):
   p=np.ascontiguousarray(p,'f8');y=np.ascontiguousarray(y,'f8')
   assert A.evidence_add(type,int(g),ptr(p),ptr(y),int(valid))
  def cachekey(dt,r,s):return int(dt),r.tobytes(),s.tobytes()
  @ns['V5CB']
  def v5call(dt,d,x,seq,v,n,m,r,y,out):
   try:
    if self.check and n<=256:
     ref=np.empty(492,'f8');assert ref5(dt,d,x,seq,v,n,m,r,y,ptr(ref))
    else:ref=None
    base,meta,raw,label=packet(n,m,r,y);i=first(0,n,base)
    if i<len(meta):
     aa=v5.unpack(raw[i:],meta[i:],label[i:,:10].reshape(-1,2,5),label[i:,10:].astype(bool))
     z=v5.basis(aa);pr=1/(1+np.exp(-np.clip(z*expert_w+expert_b,-40,40)))
     vol=np.digitize(aa['context'][:,0],v5.au['volcuts']);trend=np.where(aa['context'][:,1]<-v5.au['trendcut'],0,np.where(aa['context'][:,1]>v5.au['trendcut'],2,1));groups=(aa['hour']//4)*9+vol*3+trend
     valid=aa['v'][:,1]&(aa['t']-aa['dt']<=2000)&((aa['y'][:,:,1]>0).sum(1)==1)
     for k in range(len(pr)):add(0,groups[k],pr[k],np.array([aa['y'][k,1,1]>0]),valid[k])
    xx=arr(x,'f4',234).reshape(1,234);ss=arr(seq,'f4',210).reshape(1,210);X,current=v5.raw(xx,ss,arr(v,'f4',329).reshape(1,329),[dt])
    # The original score function still owns all specialist heads; only its
    # online aggregation is supplied by the resident causal evidence state.
    v5.score.__globals__['online']=lambda pr,t,dt0,valid,ex,truth,group:read(0,pr[0],group[0])
    try:
     a=v5.authority(X,current,np.array([[dt,dt,d+1]],'i8'),np.zeros((1,2,5),'i4'),np.zeros((1,2),bool))[0]
    finally:v5.score.__globals__['online']=v5online
    if ref is not None:self.compare('V5',ref,a,atol=2e-6)
    arr(out,'f8',492)[:]=a;return 1
   except BaseException as e:self.errors.append(str(e));print('v5 resident',e,flush=True);return 0
  @ns['LCB']
  def localcall(dt,d,raw,seq,n,m,r,s,y,out):
   try:
    if self.check and n<=256:
     ref=np.empty(129,'f8');assert refl(dt,d,raw,seq,n,m,r,s,y,ptr(ref))
    else:ref=None
    base,meta,rr,label=packet(n,m,r,y);i=first(1,n,base);sn=len(meta);ss=arr(s,'f8',sn*210).reshape(sn,210) if sn else np.empty((0,210),'f8')
    for k in range(i,sn):
     key=cachekey(meta[k,0],rr[k],ss[k]);value=cache.get(key)
     if value is None:
      lc.online=lambda pred,*args:pred
      try:
       a=lc.calculate(rr[k:k+1],ss[k:k+1],meta[k:k+1],label[k:k+1,:10].reshape(1,2,5),np.zeros((1,2),bool))[0]
      finally:lc.online=lconline
      value=(int(a[106]),a[111:115].copy())
     g,pred=value;yy=lc.targets(label[k:k+1,:10].reshape(1,2,5))[0];ok=bool(label[k,11] and meta[k,1]-meta[k,0]<=2000)
     add(1,g,pred,yy,ok)
    x=arr(raw,'f8',30).reshape(1,30);z=arr(seq,'f8',210).reshape(1,210)
    lc.online=lambda pred,t,dt0,valid,truth,grp:read(1,pred[0],grp[0]).reshape(1,4)
    try:
     a=lc.calculate(x,z,np.array([[dt,dt,d+1]],'i8'),np.zeros((1,2,5),'i4'),np.zeros((1,2),bool))[0]
    finally:lc.online=lconline
    if ref is not None:self.compare('V5_LOCAL',ref,a,atol=2e-6)
    key=cachekey(dt,x[0],z[0]);cache[key]=(int(a[106]),a[111:115].copy());cache.move_to_end(key)
    if len(cache)>512:cache.popitem(last=False)
    arr(out,'f8',129)[:]=a;return 1
   except BaseException as e:self.errors.append(str(e));print('local resident',e,flush=True);return 0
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
