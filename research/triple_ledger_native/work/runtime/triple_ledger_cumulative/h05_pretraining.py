"""H05 original cost-conditioned and lifecycle atlas pretraining interfaces.
Preserve all source clocks, original training sampling, known masks, action
identities and separate source references; no fitting, order or filter authority.
"""
import ctypes as C,json,hashlib
from collections import Counter
import numpy as np
import pandas as pd
from h04_pretraining import H04Source,original_defs,G,immutable_npz,grades,sha,Record,ro,W,SCHEDULES,NA
D=W/'original_h05/HybridGate_H05_COST_CONDITIONED'
if not D.exists():D=next((W/'original_h05').iterdir())
F=32;E=44;A=7;P=C.c_void_p;I=C.c_int;ptr=lambda x:x.ctypes.data
lib=C.CDLL(str(W/'h05_original_engine.so'));obs=C.CDLL(str(W/'h05_observer.so'));atl=C.CDLL(str(W/'h05_original_atlas.so'))
for name,args,res in [('portfolio',[P,I,P,P,P,I,P,P,P],None),('samples',[P,I,P,P,P,I,P,P,P,P,I],I),('route_multi',[P,I,P,P,P,I,P,P,I,P],None)]:
 fn=getattr(lib,name);fn.argtypes=args;fn.restype=res
obs.samples_observed.argtypes=[P,I,P,P,P,I,P,P,P,P,I,P];obs.samples_observed.restype=I
CALL=C.CFUNCTYPE(None,I,I,I,C.POINTER(C.c_float),C.POINTER(C.c_double),C.POINTER(C.c_double))
obs.observe_route.argtypes=[P,I,P,P,P,I,P,P,P,CALL];obs.observe_route.restype=None
atl.atlas.argtypes=[P,I,P,P,I,P];atl.atlas.restype=None
O=original_defs(D/'research.py',('entry_pred','route_multi'),('names',),dict(np=np,lib=lib,ptr=ptr))
FAMILIES=('cost_entry_forecast','cost_portfolio_target','event_forecast','event_target','cost_atlas')

class H05Source(H04Source):
 def __init__(self,raw,month):
  super().__init__(raw,month);self.models=immutable_npz(D/f'model_{month}.npz')
 def portfolio(self,origin,cutoff=None):
  c=len(self.q) if cutoff is None else int(cutoff)
  if not 1<c<=len(self.q):raise ValueError('H05 quote frontier')
  f,s,r=self.schedule(origin);n=np.searchsorted(f,c);q=self.q[:c];f,s,r=f[:n],s[:n],r[:n];assert (f>0).all()
  g=G['gaps'](q);x=np.zeros((n,F),'f4');rr=np.full((n,A),-1,'i2');o=np.full(n,NA,'i4');lib.portfolio(ptr(q),len(q),ptr(f),ptr(s),ptr(r),n,ptr(x),ptr(rr),ptr(o));v=[];k=[]
  for a in range(A):
   vv,kk,_=G['grade'](q,g,f,s,rr[:,a]);v.append(vv);k.append(kk)
  return q,f,s,r,g,x,rr,o,np.stack(v,1),np.stack(k,1)
 def sample_data(self,q,f,s,r):
  # Original capacity and original strict sampling are unchanged.
  N=len(f);cap=N*80;z=np.empty((cap,E),'f4');y=np.empty((cap,5),'i4');group=np.empty(cap,'i4');owner=np.empty(cap,'i4');event=np.empty(cap,'i4');n=obs.samples_observed(ptr(q),len(q),ptr(f),ptr(s),ptr(r),N,ptr(z),ptr(y),ptr(group),ptr(owner),cap,ptr(event));assert n>=0,'original H05 sample capacity';return z[:n],y[:n],group[:n],owner[:n],event[:n]
 def original_fit_inputs(self,origin,decision_month):
  if decision_month!=self.month+1 or decision_month>9:raise ValueError('original H05 previous-month fit only')
  q,f,s,r,g,x,rr,o,v,k=self.portfolio(origin);days=np.unique(q['t'][f]//86400000);split=int(days[int(.65*len(days))]*86400000);prior=q['t'][f]<split-30000
  for side in range(2):
   for a in range(A):
    ix=np.flatnonzero((s==side)&prior&k[:,a]&k[:,0]);xx=x[ix].astype('f8');y=v[ix,a]-(v[ix,0] if a else 0);n=len(ix);reg=np.eye(F)*max(10,n*.002);reg[0,0]=.1
    yield dict(family='entry',schedule=origin,group=side,action=a,rows=n,enabled=n>=100,x=ro(xx),y=ro(np.clip(y,-2000,2000)),reg=ro(reg),fill=ro(f[ix]),split_ms=split)
  # Exact original every-fourth-path sampling before C++ every-fourth-event sampling.
  ix=np.flatnonzero(prior)[::4];z,y,group,owner,event=self.sample_data(q,f[ix].copy(),s[ix].copy(),r[ix].copy())
  for c in range(6):
   mask=group==c;xx=z[mask].astype('f8');yy=y[mask].astype('f8');n=len(xx);reg=np.eye(E)*max(10,n*.002);reg[0,0]=.1
   yield dict(family='event',schedule=origin,group=c,rows=n,enabled=n>=100,x=ro(xx),y=ro(np.clip(yy,-2000,2000)),reg=ro(reg),fill=ro(f[ix][owner[mask]]),event=ro(event[mask]),split_ms=split)
 def original_calibration_inputs(self,origin,decision_month):
  if decision_month!=self.month+1 or decision_month>9:raise ValueError('original H05 calibration chronology')
  d=self.portfolio(origin);q,f,s,r,g,x,rr,o,v,k=d;day=q['t'][f]//86400000;ds=np.unique(day);split=int(ds[int(.65*len(ds))]*86400000);val=q['t'][f]>=split;days=np.unique(day[val]);m=immutable_npz(D/f'model_{decision_month}.npz');key=origin.replace(' ','_')+'__';p,adv,a=O['entry_pred'](x,s,m[key+'entry'],m[key+'enabled']);eco=m[key+'event'];ref=v[:,0];known=k[:,0]
  def row(mask,delta,added,kind,t):
   dd=np.array([delta[mask&(day==i)].sum() for i in days]);lcb=dd.mean()-dd.std(ddof=1)/np.sqrt(len(dd)) if len(dd)>1 else -np.inf;return dict(config=origin,kind=kind,threshold=t,n=int(mask.sum()),delta=int(delta[mask].sum()),added_unknown=int(added),lcb=float(lcb),daily=ro(dd),split_ms=split)
  ix=np.arange(len(f));av=v[ix,a];ak=k[ix,a]
  for t in (0,5,10,20,40,80):
   sel=val&(adv>t);yield row(sel&known&ak,av-ref,(sel&known&~ak).sum(),'portfolio',t);sel=val&(p<-t);yield row(sel&known,-ref,(sel&~known).sum(),'abstain_strict',t);yield row(sel,np.where(known,-ref,-200),0,'abstain_penalty',t)
  sub=(q,f[val].copy(),s[val].copy(),r[val].copy());ts=[5,10,20,40,80];out_all=O['route_multi'](sub,eco,np.broadcast_to(np.array(ts,'f8')[:,None,None],(len(ts),3,6)).copy())
  for ti,t in enumerate(ts):
   out=out_all[:,ti,:]
   for a0 in range(3):
    vv,kk,_=G['grade'](q,g,sub[1],sub[2],out[:,a0]);delta=np.zeros(len(f),'i8');delta[val]=vv-ref[val];mask=np.zeros(len(f),bool);mask[val]=(out[:,a0]!=r[val])&kk&known[val];added=((out[:,a0]!=r[val])&known[val]&~kk).sum();yield row(mask,delta,added,'event'+str(a0),t)
 def replay(self,origin,c,sink,anchors=None):
  if not 1<c<=len(self.q):raise ValueError('invalid H05 quote frontier')
  stats=Counter();anchors=None if anchors is None else frozenset(anchors)
  if origin=='source':
   f,s,r=self.source_anchors();n=np.searchsorted(f,c);q=self.q[:c];f,s,r=f[:n],s[:n],r[:n]
  else:q,f,s,r,g,x,rr,o,v,k=self.portfolio(origin,c)
  front=np.searchsorted(q['t'],q['t'][f]+30000,side='right');mature=front<c
  def emit(family,i,event,ready,identity,features,labels,extra):
   assert int(f[i])-1<=event<=ready<c
   if anchors is not None and int(f[i]) not in anchors:return
   stats[family]+=1;sink(Record(family,origin,self.month,int(f[i]),int(s[i]),int(event),int(ready),ro(np.asarray(identity,'i8')),ro(np.asarray(features)),ro(np.asarray(labels)),ro(np.asarray(extra))))
  # Cost-normalized source atlas (strict post-horizon witness). Preserve original
  # three stage clocks, all 16 output fields and source/entry population identity.
  out=np.zeros((len(f),3,16),'i4');atl.atlas(ptr(q),len(q),ptr(f),ptr(s),len(f),ptr(out))
  for i,j in zip(*np.where((out[:,:,0]==1)&mature[:,None])):
   u=int(f[i]);e=int(np.searchsorted(q['t'],q['t'][u]+[0,5000,15000][j],side='left')) if j else u;assert q['t'][e]-q['t'][u]==out[i,j,15];emit('cost_atlas',i,e,int(front[i]),[i,u,int(s[i]),e,j],np.empty(0,'f4'),out[i,j],np.empty(0,'i4'))
  if origin=='source':return dict(stats)
  model=self.models;key=origin.replace(' ','_')+'__';co,en,eco,th=(model[key+k] for k in ('entry','enabled','event','threshold'));p,adv,a=O['entry_pred'](x,s,co,en);ix=np.arange(len(f));sel=adv>th[0];keep=~(p<-th[1]);threshold=np.repeat(th[2:,None],6,axis=1)[None,:,:].copy();dec=O['route_multi']((q,f,s,r),eco,threshold)[:,0,:]
  req={'reference':r,'entry_policy_portfolio':np.where(sel,rr[ix,a],r).astype('i2'),'event0':dec[:,0],'event1':dec[:,1],'event2':dec[:,2],'abstention':r,'portfolio_abstention':np.where(sel,rr[ix,a],r).astype('i2')}
  with np.load(D/f'decisions_{self.month}.npz',allow_pickle=False) as arch:
   for name,a0 in req.items():
    np.testing.assert_array_equal(a0[mature],arch[key+name][:len(f)][mature]);old=np.unpackbits(arch[key+name+'__keep'])[:len(f)].astype(bool);np.testing.assert_array_equal((keep if name.endswith('abstention') else np.ones(len(f),bool))[mature],old[mature]);stats['archived_decisions']+=int(mature.sum())
  for i,u in enumerate(f):
   if anchors is not None and int(u) not in anchors:continue
   emit('cost_entry_forecast',i,int(u)-1,int(u),[i,u,int(s[i]),int(u)-1],x[i],np.array([p[i],adv[i]]),np.array([a[i],int(sel[i]),int(keep[i])],'i4'))
   if mature[i]:emit('cost_portfolio_target',i,int(u),int(front[i]),[i,u,int(s[i]),int(u)],x[i],np.r_[v[i],k[i].astype('i8'),int(o[i])],rr[i])
  # Original event observer: frozen inference only; no target accessible at event.
  ii=np.arange(len(f)) if anchors is None else np.flatnonzero(np.isin(f,list(anchors)));ff,ss,rf=f[ii].copy(),s[ii].copy(),r[ii].copy();observed=np.empty((len(ii),3),'i2');errors=[]
  @CALL
  def event(i,j,group,fp,pp,sp):
   if errors:return
   try:
    k0=int(ii[i]);emit('event_forecast',k0,j,j,[k0,int(f[k0]),int(s[k0]),j,group],np.ctypeslib.as_array(fp,shape=(E,)),np.ctypeslib.as_array(pp,shape=(5,)),np.ctypeslib.as_array(sp,shape=(3,)))
   except Exception as exc:errors.append(exc)
  obs.observe_route(ptr(q),len(q),ptr(ff),ptr(ss),ptr(rf),len(ff),ptr(eco),ptr(threshold),ptr(observed),event)
  if errors:raise errors[0]
  np.testing.assert_array_equal(observed,dec[ii]);stats['observer_decisions_checked']=int(observed.size)
  # Native pretraining source witnesses use the original every-fourth-event
  # labels on matched anchors; original historical fit separately retains the
  # exact every-fourth eligible path subset and source population.
  z,y,group,owner,event=self.sample_data(q,ff,ss,rf)
  for k0 in range(len(z)):
   i=int(ii[owner[k0]]);j=int(event[k0]);assert mature[i] and j<int(front[i]);emit('event_target',i,j,int(front[i]),[i,int(f[i]),int(s[i]),j,int(group[k0])],z[k0],y[k0],np.array([r[i]],'i4'))
  return dict(stats)
