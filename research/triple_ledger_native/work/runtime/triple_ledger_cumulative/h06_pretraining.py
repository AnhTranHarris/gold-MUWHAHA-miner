"""Original H06 candle/tick persistence and reference memory interfaces.
No new fitting, native model update or trading authority. Original monthly
memory replay remains a source reference, distinct from the native three books.
"""
import ctypes as C,json,hashlib
from collections import Counter
import numpy as np
import pandas as pd
from h04_pretraining import H04Source,original_defs,G,immutable_npz,Record,ro,W,SCHEDULES,NA
D=next((W/'original_h06').iterdir());S,F,Y=16,40,9;P=C.c_void_p;I=C.c_int;L=C.c_int64;ptr=lambda x:x.ctypes.data
lib=C.CDLL(str(W/'h06_original_scan.so'));lib.make.argtypes=[P,I];lib.make.restype=P;lib.destroy.argtypes=[P];lib.destroy.restype=None;lib.scan.argtypes=[P,P,P,P,I,P,P,P,P];lib.scan.restype=None;lib.barprobe.argtypes=[P,P,P,P,I,P];lib.barprobe.restype=None
memlib=C.CDLL(str(W/'h06_original_memory.so'));memlib.runmem.argtypes=[P,I,P,P,P,I,P,P,P,P,P,P];memlib.runmem.restype=None
obs=C.CDLL(str(W/'h06_observer.so'));UPDATE=C.CFUNCTYPE(None,I,I,I,I,I,I,L,C.c_double,C.c_double,C.c_double);FORECAST=C.CFUNCTYPE(None,I,I,I,I,I,I,L,I,I,I,C.POINTER(C.c_double));obs.observe_memory.argtypes=[P,I,P,P,P,I,P,P,P,P,P,P,UPDATE,FORECAST];obs.observe_memory.restype=None
O=original_defs(D/'research.py',('scan','preds','route','atlas','candle_qa','path_qa'),('WIDTHS','VAR','cols'),dict(np=np,lib=lib,ptr=ptr,S=S,F=F,Y=Y,NA=NA))
FAMILIES=('persistence_forecast','persistence_target','reference_memory_forecast','reference_memory_update')
MEM_NAMES=('actual_own','perfect_context','dual_context')

class H06Source(H04Source):
 def __init__(self,raw,month):
  super().__init__(raw,month);self.models=immutable_npz(D/f'model_{month}.npz')
 def data(self,origin,cutoff=None):
  c=len(self.q) if cutoff is None else int(cutoff)
  if not 1<c<=len(self.q):raise ValueError('H06 quote frontier')
  f,s,r=self.source_anchors() if origin=='source' else self.schedule(origin);n=np.searchsorted(f,c);q=self.q[:c];f,s,r=f[:n],s[:n],r[:n];engine=lib.make(ptr(q),len(q));assert engine
  try:d=O['scan'](engine,f,s,r)
  finally:lib.destroy(engine)
  return q,f,s,r,d
 def original_fit_inputs(self,origin,decision_month):
  if decision_month!=self.month+1 or decision_month>9:raise ValueError('original H06 previous-month fit only')
  q,f,s,r,d=self.data(origin);x,o,y,g=d;days=np.unique(q['t'][f]//86400000);split=int(days[int(.65*len(days))]*86400000);train=q['t'][f]<split-30000
  for a,cc in enumerate(O['cols']):
   for group in range(6):
    ii,jj=np.nonzero((g==group)&train[:,None]&(o>0));ii=ii[::3];jj=jj[::3];xx=x[ii,jj][:,cc].astype('f8');yy=y[ii,jj];sampled=len(ii)
    for h in range(7):
     targ=yy[:,h] if h<3 else (yy[:,3]==h-3).astype('i4');valid=yy[:,h if h<3 else 3]!=NA
     if h==0:valid&=(o[ii,jj]<r[ii])&(r[ii]>0)
     z=xx[valid];v=np.clip(targ[valid],-2000,2000);reg=np.eye(len(cc))*max(5,len(v)*.001);reg[0,0]=.01
     yield dict(schedule=origin,model=a,group=group,head=h,sampled=sampled,rows=len(v),enabled=len(v)>=100,columns=ro(cc),x=ro(z),y=ro(v),reg=ro(reg),fill=ro(f[ii[valid]]),event=ro(f[ii[valid]]+o[ii[valid],jj[valid]]),split_ms=split)
 def original_calibration_inputs(self,origin,decision_month):
  if decision_month!=self.month+1 or decision_month>9:raise ValueError('original H06 calibration chronology')
  q,f,s,r,d=self.data(origin);gap=G['gaps'](q);v,bk,_=G['grade'](q,gap,f,s,r);day=q['t'][f]//86400000;ds=np.unique(day);split=int(ds[int(.65*len(ds))]*86400000);val=q['t'][f]>=split;days=np.unique(day[val]);co=immutable_npz(D/f'model_{decision_month}.npz')[origin+'__coef'];p=O['preds'](d,co)
  for k,name in enumerate(O['VAR']):
   for th in (0,5,10,20,40,80):
    rq,kind=O['route'](q,f,r,d,p,k,th);w,kk,_=G['grade'](q,gap,f,s,rq);changed=val&(rq!=r);common=changed&kk&bk;added=(changed&bk&~kk).sum();delta=w-v;dd=np.array([delta[common&(day==i)].sum() for i in days]);lcb=dd.mean()-dd.std(ddof=1)/np.sqrt(len(dd)) if len(dd)>1 else -np.inf
    yield dict(config=origin,policy=name,threshold=th,common=int(common.sum()),delta=int(delta[common].sum()),new_unknown=int(added),lcb=float(lcb),daily=ro(dd),split_ms=split)
 def replay(self,origin,c,sink,anchors=None):
  q,f,s,r,d=self.data(origin,c);x,o,y,g=d;front=np.searchsorted(q['t'],q['t'][f]+30000,side='right');mature=front<c;stats=Counter();anchors=None if anchors is None else frozenset(anchors)
  def emit(family,i,event,ready,identity,features,labels,extra):
   assert int(f[i])<event<=ready<c
   if anchors is not None and int(f[i]) not in anchors:return
   stats[family]+=1;sink(Record(family,origin,self.month,int(f[i]),int(s[i]),int(event),int(ready),ro(np.asarray(identity,'i8')),ro(np.asarray(features)),ro(np.asarray(labels)),ro(np.asarray(extra))))
  if origin=='source':
   for i,j in zip(*np.where((o>0)&(y[:,:,3]!=NA)&mature[:,None])):
    e=int(f[i])+int(o[i,j]);emit('persistence_target',i,e,int(front[i]),[i,int(f[i]),int(s[i]),e,j,int(g[i,j])],x[i,j],y[i,j],np.array([r[i]],'i4'))
   return dict(stats)
  co,th=(self.models[origin+'__'+name] for name in ('coef','threshold'));p=O['preds'](d,co);dec={'reference':(r,np.zeros(len(f),'i1'))}
  for k,name in enumerate(O['VAR']):dec[name]=O['route'](q,f,r,d,p,k,th[k])
  with np.load(D/f'decisions_{self.month}.npz',allow_pickle=False) as arch:
   for name,(req,kind) in dec.items():
    np.testing.assert_array_equal(req[mature],arch[origin+'__'+name][:len(f)][mature]);np.testing.assert_array_equal(kind[mature],arch[origin+'__'+name+'__kind'][:len(f)][mature]);stats['archived_policy_coordinates']+=int(mature.sum())*2
  for i,j in zip(*np.where(o>0)):
   if anchors is not None and int(f[i]) not in anchors:continue
   e=int(f[i])+int(o[i,j]);identity=[i,int(f[i]),int(s[i]),e,j,int(g[i,j])];emit('persistence_forecast',i,e,e,identity,x[i,j],p[:,i,j],np.empty(0,'i4'))
   if mature[i]:emit('persistence_target',i,e,int(front[i]),identity,x[i,j],y[i,j],np.array([r[i]],'i4'))
  # Deterministic original simulated reference book replay, never native update.
  # Full unfiltered original schedule retained to preserve memory state and clocks.
  out=np.zeros((len(f),3),'i2');qa=np.zeros(7,'i8');errs=[]
  @UPDATE
  def update(book,i,a,j,k,base,t,v,pe,res):
   if errs:return
   try:
    if anchors is not None and int(f[i]) not in anchors:return
    ready=int(np.searchsorted(q['t'],t,side='left'))
    if ready>=c:return
    e=int(f[i])+j;assert t==int(q['t'][f[i]])+32001 and ready>=int(front[i]);emit('reference_memory_update',i,e,ready,[i,int(f[i]),int(s[i]),e,a,int(book),k,base,t],x[i,a],np.array([v,pe,res]),np.array([r[i]],'i4'))
   except Exception as exc:errs.append(exc)
  @FORECAST
  def forecast(policy,i,a,j,k,base,t,pk,ak,trigger,values):
   if errs:return
   try:
    if anchors is not None and int(f[i]) not in anchors:return
    e=int(f[i])+j;assert t==q['t'][e];emit('reference_memory_forecast',i,e,e,[i,int(f[i]),int(s[i]),e,a,policy,k,base,t],x[i,a],np.ctypeslib.as_array(values,shape=(8,)),np.array([pk,ak,trigger],'i4'))
   except Exception as exc:errs.append(exc)
  obs.observe_memory(ptr(q),len(q),ptr(f),ptr(s),ptr(r),len(f),ptr(x),ptr(o),ptr(y),ptr(g),ptr(out),ptr(qa),update,forecast)
  if errs:raise errs[0]
  # Compare original memory implementation as well as archived mature decisions.
  expected=np.zeros_like(out);counts=np.zeros_like(qa);memlib.runmem(ptr(q),len(q),ptr(f),ptr(s),ptr(r),len(f),ptr(x),ptr(o),ptr(y),ptr(g),ptr(expected),ptr(counts));np.testing.assert_array_equal(out,expected);np.testing.assert_array_equal(qa,counts)
  with np.load(D/f'memory_decisions_{self.month}.npz',allow_pickle=False) as arch:
   for k,name in enumerate(MEM_NAMES):np.testing.assert_array_equal(out[mature,k],arch[origin+'__'+name][:len(f)][mature]);stats['archived_memory_decisions']+=int(mature.sum())
  stats['source_memory_counts']=qa.tolist();return dict(stats)
