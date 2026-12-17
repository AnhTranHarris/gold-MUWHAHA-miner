"""4G original incremental early-exit learner; reuse native 4A/4B events.
No fitting, model publication or new order authority. Frozen source forecasts
and independent native-book training inputs are intentionally distinct.
"""
from collections import Counter, defaultdict
from inspect import signature
from types import MappingProxyType, SimpleNamespace
import json
import numpy as np
from h06r4c_pretraining import W,H,D as DEP,CONFIGS,lib,ptr,ro,sha,gaps,original_defs,verify_oracle,freeze
from h06r4f_sequence_connection import ORIGINAL as F4,D as F4D
from h06r4d_event_connection import SurfaceEvent
import lightgbm as lgb
D=next(DEP.glob('*CYCLE4G*')); S,F=64,40; LAT=(0,250,1000); MODES=('tick','context','ledger'); ROLES=('harvest','loss','both'); INF=2**30
class Paths:
 def __truediv__(self,k):return {'H06R4C':W/'original_h06r_cycle4c','H06R4F':F4D}[k]
from h06r4u_pretraining import f4 as F4SOURCE
h=SimpleNamespace(**H,load_entries=freeze.load_entries)
f4=SimpleNamespace(ledger=F4SOURCE.ledger,ridge=F4['ridge'],score=F4SOURCE.score)
G=original_defs(D/'run.py',('extract','source','data','teacher_fit','basis','fit','predict','decision','score'),(),dict(np=np,lgb=lgb,lib=lib,ptr=ptr,S=S,F=F,LAT=LAT,CF=CONFIGS,MODES=MODES,ROLES=ROLES,INF=INF,f4=f4,h=h,B=Paths()))
class FrozenIncremental:
 def __init__(self,month):
  self.month=month; pins=json.loads((D/f'complete_{month}.json').read_text())['files'];names=[f'{k}_{month}.{ext}' for k,ext in [('teacher','npz'),('models','json'),('gates','json'),('decisions','npz')]]
  for name in names:
   if sha(D/name)!=pins[name]:raise ValueError('4G original archive mismatch: '+name)
  with np.load(D/names[0],allow_pickle=False) as z:self.teacher=ro(z['teacher'])
  self.models={m:{int(g):lgb.Booster(model_str=v) for g,v in bank.items()} for m,bank in json.loads((D/names[1]).read_text()).items()};self.gates=json.loads((D/names[2]).read_text())
  if month>1 and (set(self.models)!=set(MODES) or set(self.gates)!={m+'_'+r for m in MODES for r in ROLES}):raise ValueError('4G frozen policy coverage')
 def predict(self,x,g):
  z={'x':x,'g':g};return {m:ro(G['predict'](z,self.teacher,m,bank)) for m,bank in self.models.items()}
 def requests(self,z,pred):
  out={'reference':ro(z['r'])}
  for m,p in pred.items():
   for r in ROLES:
    k=m+'_'+r;t=self.gates[k];out[k+'_shadow']=ro(G['decision'](z,p,0,r));out[k+'_gated']=ro(z['r'] if t is None else G['decision'](z,p,t,r))
  return MappingProxyType(out)
class IncrementalEvent(SurfaceEvent):
 def __init__(self,*a,**kw):
  super().__init__(*a,**kw);self.incremental=FrozenIncremental(self.month);self.incremental_forecasts={}
 def observe(self,*args):
  if not super().observe(*args):return 0
  try:
   key=(args[0],args[2],args[3]);e=self.events[key]
   # 4G source target inference uses natural events only, no forced endpoint.
   if e['flags']&1:self.incremental_forecasts[key]=self.incremental.predict(e['x'][None,:],np.array([e['g']],'i1'))
   return 1
  except Exception as e:self.error=repr(e);return 0
class IncrementalSource:
 def __init__(self,provider):
  self.provider=provider;self.q=provider.q;self.month=provider.month;self.gap=gaps(self.q);self.frozen=FrozenIncremental(self.month);self.cache={}
 def sample(self,pop):
  if pop in self.cache:return self.cache[pop]
  if pop not in ('source',*CONFIGS):raise ValueError('4G source population')
  e=lib.make(ptr(self.q),len(self.q));assert e
  try:
   if pop=='source':
    verify_oracle(self.month);z=G['source'](e,self.q,self.gap,self.month)
   else:
    z,_=G['data'](e,self.q,self.gap,self.month,pop)
    with np.load(D/f'decisions_{self.month}.npz',allow_pickle=False) as a:np.testing.assert_array_equal(z['idx'],a[pop+'_indices'])
  finally:lib.destroy(e)
  self.cache[pop]=z;return z
 def view(self,pop,side,cutoff):
  if side not in (0,1) or not 0<cutoff<=len(self.q):raise ValueError('4G source frontier')
  z=self.sample(pop)
  if pop=='source':
   front=np.searchsorted(self.q['t'],z['times']+30000,side='right');k=(z['g']//3==side)&(front<cutoff);return MappingProxyType(dict(x=ro(z['x'][k]),g=ro(z['g'][k]),y=ro(z['y'][k]),times=ro(z['times'][k]),ready=ro(front[k]),reference_only=True))
  front=np.searchsorted(self.q['t'],z['times']+30000,side='right');keep=(z['s']==side)&(front<cutoff);ix=np.flatnonzero(keep);events=keep[z['i']];remap=np.full(len(keep),-1,'i4');remap[ix]=np.arange(len(ix),dtype='i4')
  p={k:ro(z[k][keep]) for k in ('idx','f','s','r','times')};p.update({k:ro(z[k][events]) for k in ('x','g','o','delta','known')});p['i']=ro(remap[z['i'][events]]);p['ready']=ro(front[keep]);p['requests']=self.frozen.requests(p,self.frozen.predict(p['x'],p['g']));p['reference_only']=True;return MappingProxyType(p)
class IncrementalReceiver:
 def __init__(self,parent,live,states,source=None):
  self.parent,self.live,self.states=parent,live,states;self.source=source;self.cache={};self.lanes={};self.stats=Counter();self.by_path=defaultdict(list)
  for key,pred in live.incremental_forecasts.items():self.by_path[key[:2]].append((key,live.events[key],pred))
  for ident,p in parent.cache.items():
   if p is not None:self.cache[ident]=self.block(p)
 def block(self,p):
  trade,book,side=p['identity'];f=int(p['fill']);ready=int(p['ready']);r=int(p['requests']['reference'][0]);ref=p['grades']['reference'];known=np.asarray(ref['known']).reshape(-1).astype(bool);cash=np.asarray(ref['cash']).reshape(-1);ex=np.asarray(ref['exit']).reshape(-1);assert len(known)==len(cash)==len(ex)==3
  end=int(ex[0]) if known[0] else -1;sign=-1 if book==2 else 1;rows=[];q=self.live.q[:ready];gap=self.live.gap[:ready]
  for key,e,pred in self.by_path[trade,side]:
   j=key[2];off=j-f
   if j>=ready or (r>0 and off>=r):continue
   if book==0 and (e['actual']!=side or not e['actual_open']):continue
   if book!=0 and (end<0 or j>end):continue
   v=[];valid=[];ends=[]
   for k,lat in enumerate(LAT):
    vv,kk,ee=H['grade'](q,gap,np.array([f],'i4'),np.array([side],'i1'),np.array([off],'i4'),lat);observed=bool(kk[0]) and known[k] and int(ee[0])<=end
    valid.append(observed);v.append(int(vv[0])-int(cash[k]) if observed else 0);ends.append(int(ee[0]) if observed else -1)
   rows.append((e,pred,off,tuple(v),tuple(valid),tuple(ends)))
  return MappingProxyType(dict(identity=p['identity'],fill=f,ready=ready,book=book,side=side,sign=sign,reference=r,reference_cash=ro(cash.copy()),reference_known=ro(known.copy()),events=tuple(rows),observed_signed_cash=p.get('observed_signed_cash')))
 def consume(self):
  for key,state in self.states.items():
   lane,origin=key;t=tuple(state.identity.teacher);ps=[self.cache[p['identity']] for p in self.parent.origin_rows(lane,origin,min(self.live.cutoff,self.parent.cutoff)) if p['identity'] in self.cache];assert all((p['book'],p['side'])==t for p in ps)
   rows=[(i,*e) for i,p in enumerate(ps) for e in p['events']];sg=-1 if t[0]==2 else 1
   i=np.array([v[0] for v in rows],'i4');x=np.asarray([v[1]['x'] for v in rows],'f4').reshape(-1,F);g=np.array([v[1]['g'] for v in rows],'i1');o=np.array([v[3] for v in rows],'i4');d=np.asarray([v[4] for v in rows],'i4').reshape(-1,3);known=np.asarray([v[5] for v in rows],bool).reshape(-1,3);joint=known.all(1);objective=np.where(joint,(sg*d).min(1),0).astype('i4');z={k:ro(v) for k,v in dict(f=np.array([p['fill'] for p in ps],'i4'),s=np.array([p['side'] for p in ps],'i1'),r=np.array([p['reference'] for p in ps],'i4'),times=np.array([self.live.q['t'][p['fill']] for p in ps],'i8'),i=i,x=x,g=g,o=o,delta=objective,known=joint).items()}
   # Frozen reference policy uses recorded event forecasts, not mature targets.
   pred={m:ro(np.asarray([v[2][m][0] for v in rows],'f4')) for m in self.live.incremental.models};requests=self.live.incremental.requests(z,pred)
   self.lanes[key]=MappingProxyType(dict(teacher=t,data=MappingProxyType(z),signed_deltas=ro(d),known_latencies=ro(known),frozen_forecasts=MappingProxyType(pred),frozen_reference_requests=requests,paths=tuple(ps),original_fit=G['fit'],original_teacher_fit=G['teacher_fit'],prior_native_available=False))
   self.stats.update(paths=len(ps),events=len(rows),joint_labels=int(joint.sum()),nonempty=int(bool(ps)),frozen_prediction_links=len(rows)*len(pred))
  return dict(self.stats,lanes=len({k[0] for k in self.lanes}),recipient_origins=len(self.lanes),policy_interfaces=9*len(self.lanes),fit_called=False,authority_changed=False)
 def reference_inputs(self,key,origin,pop,cutoff):
  if self.source is None:raise RuntimeError('4G source unavailable')
  return self.source.view(pop,self.lanes[key,origin]['teacher'][1],cutoff)
 def fold(self,key,origin,early,split,source_teacher,teacher_coefficients=None):
  z=self.lanes[key,origin]['data'];t=z['times'];mask=ro((t>=early)&(t+30000<split));cal=ro(t>=split)
  if not early<split:raise ValueError('4G prior chronology')
  return MappingProxyType(dict(teacher=signature(G['teacher_fit']).bind(source_teacher,early),learners={m:signature(G['fit']).bind(z,teacher_coefficients,m,mask) for m in MODES},calibration_mask=cal,prior_teacher_available=teacher_coefficients is not None,fit_called=False))
 def fit(self,*a,**kw):raise PermissionError('4G training disabled')
