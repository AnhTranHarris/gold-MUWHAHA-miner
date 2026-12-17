"""Additive 4H/4I original clock/target observer and matured recipient adapter. No fit."""
import ctypes as C,json,zipfile,io
from collections import Counter
from types import SimpleNamespace,MappingProxyType
from inspect import signature
import numpy as np,pandas as pd
from h06r4c_pretraining import W,D,H,CONFIGS,original_defs,ro,ptr,sha,gaps,freeze
from h06r4u_pretraining import f4 as F4
from h06r4t_event_connection import R61FillConsumer
HD=next(D.glob('*CYCLE4H*'))/'H06R4H';ID=next(D.glob('*CYCLE4I*'))/'H06R4I';P=C.c_void_p;I=C.c_int
L=C.CDLL(str(W/'h06r4h_original_clock.so'));T=C.CDLL(str(W/'h06r4i_original_targets.so'));U=C.CDLL(str(W/'h06r4i_signed_targets.so'))
def api(lib,name,args,ret=None):
 f=getattr(lib,name);f.argtypes=args;f.restype=ret;return f
api(L,'make',[P,I],P);api(L,'destroy',[P]);api(L,'feat',[P,P,P,I,P]);api(L,'peaks',[P,I,P,I,P]);api(T,'hits',[P,I,P,P,P,P,I,I,P,P]);api(U,'hits_signed',[P,I,P,P,P,P,I,I,I,P,P])
class Paths:
 def __truediv__(self,k):return {'H06R4C':W/'original_h06r_cycle4c','H06R4H':HD}[k]
h=SimpleNamespace(**H,load_entries=freeze.load_entries)
A=original_defs(HD/'run.py',('mfeat','book','memories','original','aligned','data','source','ridge','pred','features','fit','choice','score'),('H','LAT','WINDOWS','MODES','NF'),dict(np=np,pd=pd,zipfile=zipfile,io=io,L=L,ptr=ptr,V6=D/'AOVL30_v6_dual_ledger_corrective_research.zip',h=h,f4=F4,CF=CONFIGS,B=Paths()))
B=original_defs(ID/'run.py',('geometry','extract','features','candidates','fit','decision'),('MULT','K','MODES'),dict(np=np,L=T,ptr=ptr,h=h,h4=SimpleNamespace(**A),CF=CONFIGS,B=Paths(),LAT=A['LAT']))
LAT=A['LAT'];CLOCK=A['H'];G=A['MODES'];J=B['MODES']
def bank(d,m,modes):
 n=f'models_{m}.npz';g=f'gates_{m}.json';pins=json.loads((d/f'complete_{m}.json').read_text())
 for k in (n,g):assert sha(d/k)==pins[k],k
 with np.load(d/n,allow_pickle=False) as z:b={k:ro(z[k]) for k in z.files}
 gates=json.loads((d/g).read_text())
 if m>1:assert set(b)==set(modes)|{'teacher'} and set(gates)==set(modes)
 return b,gates
class ClockFillConsumer(R61FillConsumer):
 def __init__(self,*args,**kwargs):
  super().__init__(*args,**kwargs);self.clock_fills={};self.market=L.make(ptr(self.source.q),self.source.cutoff);assert self.market
 def _fill(self,trade,fill,actual):
  if not super()._fill(trade,fill,actual):return 0
  try:
   self.clock_fills[trade]=(fill,actual,ro(A['mfeat'](self.market,np.array([fill,fill],'i4'),np.array([0,1],'i1'))));return 1
  except Exception as exc:self.error=repr(exc);return 0
 def release_clock(self):
  if self.market:L.destroy(self.market);self.market=None
class OriginalPopulation:
 def __init__(self,q,m):self.q=q;self.month=m;self.gap=gaps(q);self.oa,self.op=A['original'](m,q)
 def get(self,family,pop):
  e=L.make(ptr(self.q),len(self.q));assert e
  try:
   if pop=='source':z,_=A['source'](self.month,self.q,self.gap,e,self.oa,self.op)
   elif family=='4H':z,_=A['data'](self.month,self.q,self.gap,e,pop,self.oa,self.op)
   else:z,_=B['extract'](self.month,self.q,self.gap,e,pop,self.oa,self.op)
  finally:L.destroy(e)
  if pop!='source':
   with np.load((HD if family=='4H' else ID)/f'decisions_{self.month}.npz',allow_pickle=False) as a:np.testing.assert_array_equal(z['idx'],a[pop+'_indices'])
  return z
 def view(self,family,pop,side,frontier_ms):
  z=self.get(family,pop);mask=(z['s']==side)&(z['t']+32000<frontier_ms);return MappingProxyType({k:ro(v[mask]) for k,v in z.items()})
def scalar(v):return int(np.asarray(v).reshape(-1)[0])
def endpoint(p):
 g=p['grades']['reference'];return scalar(g['exit']) if scalar(g['known']) else -1
def mature_books(q,packets):
 books=[[],[],[]]
 for p in packets:
  b,s=p['book'],p['side'];f=p['fill'];e=endpoint(p)
  if e<0 or e>=len(q):continue
  if b==0 and p.get('observed_exit')!=e:continue
  v=scalar(p['grades']['reference']['cash']);age=int(q['t'][e]-q['t'][f]);ready=max(int(q['t'][p['ready']]),int(q['t'][f])+32000)
  if (b==1 and v<=0) or (b==2 and v>=0):continue
  books[b].append([ready,s,-v if b==2 else v,age])
 return [ro(np.array(x,'i8').reshape(-1,4)) for x in books]
def labels(q,gap,p,req,end):
 req=np.asarray(req,'i4').reshape(-1);f=np.full(len(req),p['fill'],'i4');s=np.full(len(req),p['side'],'i1');r=p['grades']['reference'];refknown=np.asarray(r['known']).reshape(-1);refcash=np.asarray(r['cash']).reshape(-1);assert len(refknown)==len(refcash)==3;values=[];known=[]
 for k,lat in enumerate(LAT):
  v,ok,e=H['grade'](q,gap,f,s,req,lat);ok=ok & bool(refknown[k]) & (e<=end);values.append(v-int(refcash[k]));known.append(ok)
 signed=np.stack(values,1);valid=np.stack(known,1);joint=valid.all(1);sign=-1 if p['book']==2 else 1
 return ro(np.where(joint,(sign*signed).min(1),0).astype('i4')),ro(joint),ro(np.where(valid,signed,0)),ro(valid)
class ClockTargetReceiver:
 def __init__(self,parent,live,states,month):
  self.parent,self.live,self.states=parent,live,states;self.q=parent.q[:parent.cutoff];self.gap=gaps(self.q);self.cutoff=parent.cutoff;self.month=month
  self.source=OriginalPopulation(live.source.q,month);self.cb,self.cg=bank(HD,month,G);self.tb,self.tg=bank(ID,month,J);self.cache={};self.lanes={};self.stats=Counter();self.target_stats=Counter()
  packets=[p for p in parent.cache.values() if p is not None];self.books=mature_books(self.q,packets)
  for p in packets:self.cache[p['identity']]=self.block(p)
 def block(self,p):
  q=self.q;f=int(p['fill']);book=int(p['book']);side=int(p['side']);end=endpoint(p);ready=int(p['ready']);t=np.array([q['t'][f]],'i8');s=np.array([side],'i1');ff=np.array([f],'i4');ref=scalar(p['requests']['reference']);trade=p['identity'][0]
  fill,actual,features=self.live.clock_fills[trade];assert fill==f and (book!=0 or actual==side);x=features[side:side+1]
  va,vp=A['memories'](self.source.oa,self.source.op,t,s);aa,ap=A['memories'](self.books[0],self.books[2 if book==2 else 1],t,s)
  j=int(np.searchsorted(q['t'],t[0]+3000));ok=j<len(q) and j>f and q['t'][j]<=t[0]+4000 and self.gap[j]==self.gap[f] and j<=end and j<ready
  j=j if ok else f;mark=int(q['b'][j]-q['a'][f]-2 if side==0 else q['b'][f]-q['a'][j]-2)
  x2=np.column_stack([A['mfeat'](self.live.market,np.array([j],'i4'),s),[np.tanh(mark/100.)],[(q['t'][j]-t[0])/30000.]]).astype('f4')
  bound=min(ready,end+1) if end>=f else f+1;qq=q[:bound];gg=self.gap[:bound]
  req=np.maximum(f+1,np.searchsorted(qq['t'],t[0]+CLOCK))-f;req=np.where(req+f<bound,req,-1).astype('i4')
  d,k,sd,kl=labels(qq,gg,p,req,end);z=dict(f=ff,s=s,r=np.array([ref],'i4'),t=t,x=x,x2=x2,ok=np.array([ok]),replan_off=np.array([j-f],'i4'),va=va,vp=vp,aa=aa,ap=ap,req=req[None,:],delta=d[None,:],known=k[None,:]);z={k:ro(v) for k,v in z.items()}
  target,stop=B['geometry'](x,aa,ap);target=np.ascontiguousarray(target,'i4');stop=np.ascontiguousarray(stop,'i4');hit=np.full((1,10),-1,'i4');guard=hit.copy()
  if bound>f+1:
   if book==2:U.hits_signed(ptr(qq),len(qq),ptr(ff),ptr(s),ptr(target),ptr(stop),1,10,-1,ptr(hit),ptr(guard))
   else:T.hits(ptr(qq),len(qq),ptr(ff),ptr(s),ptr(target),ptr(stop),1,10,ptr(hit),ptr(guard))
  tm=int(np.searchsorted(qq['t'],t[0]+28000))-f;tm=tm if 0<tm and tm+f<bound else -1
  early=np.where((hit>0)&((ref<=0)|(hit<ref)),hit,ref);ind=np.where(hit>0,hit,tm);grd=np.where(guard>0,guard,tm);ir=np.column_stack([early,ind,grd]).astype('i4');di,ki,si,li=labels(qq,gg,p,ir,end)
  zi={k:v for k,v in z.items() if k not in ('req','delta','known')};zi.update(req=ro(ir),delta=ro(di[None,:]),known=ro(ki[None,:]),target=ro(target),hit=ro(hit),guard=ro(guard),stop=ro(stop))
  return MappingProxyType(dict(identity=p['identity'],clock=MappingProxyType(z),target=MappingProxyType(zi),clock_signed=sd,clock_latency_known=kl,target_signed=si,target_latency_known=li,ready=ready,observed_cash=p.get('observed_signed_cash'),observed_exit=p.get('observed_exit'),teacher=(book,side)))
 def consume(self):
  for key,state in self.states.items():
   lane,origin=key;t=tuple(state.identity.teacher);ps=[self.cache[p['identity']] for p in self.parent.origin_rows(lane,origin,self.cutoff) if p['identity'] in self.cache];assert all(p['teacher']==t for p in ps)
   if not ps:continue
   for family,modes,bank0,gates,ns,stat,decision in [('clock',G,self.cb,self.cg,A,self.stats,'choice'),('target',J,self.tb,self.tg,B,self.target_stats,'decision')]:
    z={k:ro(np.concatenate([p[family][k] for p in ps])) for k in ps[0][family]};tc=bank0['teacher'];req={};forecast={};jobs={}
    for m in modes:
     xx=ns['features'](z,m,tc);assert np.isfinite(xx).all();forecast[m]=ro(xx)
     if m in bank0:
      shadow,j,v=ns[decision](z,m,tc,bank0[m],0);req[m+'_shadow']=ro(shadow);req[m+'_gated']=ro(z['r'] if gates[m] is None else ns[decision](z,m,tc,bank0[m],gates[m])[0]);stat['frozen_reference_requests']+=len(shadow)
     jobs[m]=ns['fit']
    self.lanes[key,family]=MappingProxyType(dict(teacher=t,inputs=MappingProxyType(z),features=MappingProxyType(forecast),requests=MappingProxyType(req),fit_functions=MappingProxyType(jobs),paths=tuple(ps),original_prior_available=False,reference_only=True))
    stat.update(nonempty=1,paths=len(ps),known_labels=int(z['known'].sum()),feature_coordinates=sum(v.size for v in forecast.values()),policy_interfaces=len(modes))
    if family=='target':stat.update(target_hits=int((z['hit']>0).sum()),guard_hits=int((z['guard']>0).sum()))
  return tuple(dict(s,recipient_origins=len({key for key,f in self.lanes if f==family}),lanes=len({key[0] for key,f in self.lanes if f==family}),fit_called=False,authority_changed=False) for s,family in [(self.stats,'clock'),(self.target_stats,'target')])
 def fold(self,key,family,early,split,teacher_coefficients):
  z=self.lanes[key,family]['inputs'];mask=ro((z['t']>=early)&(z['t']+32000<split));cal=ro(z['t']>=split)
  if not early<split:raise ValueError('invalid chronology')
  return MappingProxyType(dict(learners={m:signature(fn).bind(z,m,teacher_coefficients,mask) for m,fn in self.lanes[key,family]['fit_functions'].items()},calibration_mask=cal,fit_called=False))
 def fit(self,*a,**kw):raise PermissionError('4H/4I training disabled')
