"""4N native landmark observer, mature economic targets and independent learner bindings.
No trading authority. Original source banks are reference evidence, never native state.
"""
from dataclasses import dataclass,replace
from types import MappingProxyType,SimpleNamespace
from inspect import signature
from collections import Counter
import ctypes as C
import numpy as np
from h06r4n_source import HypothesisSource,N,MODES,ROLES,AGES,NA,LAT,CF,W,H,ro,hh,original_defs,DEP
from h06r4r_event_consumer import api
from r99_r61_ordinary_consumers import LANES
# Load the exact source scoring function once; each call consumes distinct
# native grade witnesses. No refit or formula change.
def score_native(z,rr,grade,lat,mask=None,sign=1):
 li=LAT.index(lat);a=(sign*grade['cash'][:,li],grade['known'][:,li],grade['exit'][:,li]);b=(sign*z['refcash'][:,li],z['refknown'][:,li],z['refexit'][:,li]);witness=iter((a,b))
 import types
 f=types.FunctionType(_SCORE.__code__,dict(np=np,h=SimpleNamespace(grade=lambda *args:next(witness))),_SCORE.__name__)
 return f(None,None,z['f'],z['s'],z['r'],rr,np.ones(len(rr),bool) if mask is None else mask,lat)
_SCORE=original_defs(next(DEP.glob('*CYCLE4F*'))/'run.py',('score',),(),dict(np=np,h=None))['score']
P=C.c_void_p; OBS=C.CFUNCTYPE(C.c_int,C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_int)

def lane_teacher(key,origin):
 if key not in LANES or origin not in ('own','peer'):raise ValueError('4N recipient identity')
 t=key[:2] if origin=='own' else key[2:]
 if t[0]<0:raise ValueError('no peer on own lane')
 return t

def combine(a,b,r):return np.where(a==r,b,np.where(b==r,a,np.minimum(a,b)))

def policies(z,bank,gates):
 out={'reference':z['r']}
 for mode,p in bank.items():
  for role in ROLES:
   name=mode+'_'+role;out[name]=N['decide'](z,p,gates.get(name),role);out[name+'_shadow']=N['decide'](z,p,0,role)
  out[mode+'_combined']=combine(out[mode+'_profit'],out[mode+'_loss'],z['r'])
 return out

@dataclass(frozen=True)
class StateIdentity:
 recipient:tuple;origin:str;teacher:tuple;decision_month:int;prior_month:int;frontier:int
@dataclass(frozen=True)
class HypothesisState:
 identity:StateIdentity;teacher_bank:object;banks:object;gates:object

def validate_state(state,month):
 if not isinstance(state,HypothesisState):raise ValueError('4N typed native state required')
 i=state.identity;t=lane_teacher(i.recipient,i.origin)
 if i.teacher!=t or i.decision_month!=month or i.prior_month!=month-1:raise ValueError('4N native state identity/chronology')
 def validate(bank,shape):
  for g,w in bank.items():
   if g//3!=t[1] or w.shape!=shape or w.flags.writeable or not np.isfinite(w).all():raise ValueError('4N native bank shape/side')
 width=N['base'](np.zeros((1,32),'f4'),'dehv').shape[1]
 validate(state.teacher_bank,(width+1,4))
 if set(state.banks)!=set(MODES) or set(state.gates)!={m+'_'+r for m in MODES for r in ROLES}:raise ValueError('4N complete mode and gate schema')
 for mode,bank in state.banks.items():validate(bank,(10 if mode=='economic' else width+1+(4 if mode=='teacher_dehv' else 0),2))
 if any(v not in (None,0,10,25,50) for v in state.gates.values()):raise ValueError('4N original threshold contract')
 if state.teacher_bank or any(state.banks.values()):
  raw=W.parent/'tl_range05_scratch/raw'/f'month{i.prior_month:02}.bin'
  if i.frontier!=raw.stat().st_size//16-1:raise ValueError('4N nonempty native state requires full prior frontier')
 return i.recipient,i.origin

class HypothesisEvent:
 def __init__(self,lib,h,raw,month,cutoff,states=()):
  self.lib=lib;self.handle=h;self.source=HypothesisSource(raw,month);self.q=self.source.q[:cutoff];self.cutoff=cutoff;self.gap=self.source.gap[:cutoff];self.events={};self.banks={};self.advisory={};self.error=None;self.last=-1;self.calls=0;self.ages=Counter();self.lanes=Counter();self.state_reads=0
  for st in states:
   key=validate_state(st,month)
   if key in self.banks:raise ValueError('duplicate 4N native state')
   self.banks[key]=st
  self.cb=OBS(self.observe);assert api(lib,'hg_h06r4n_bind',[P,OBS])(h,self.cb)
 def observe(self,trade,f,actual,j,mask,actual_open):
  try:
   assert self.last<=j<self.cutoff and f<j;self.last=j;self.calls+=1
   for side in (0,1):
    z,_=N['feature'](self.q[:j+1],np.array([f],'i4'),np.array([side],'i1'),np.array([-1],'i4'),False)
    take=np.flatnonzero((z['o']==j-f)&np.isin(z['age'],[a for a in range(10) if mask&(1<<a)]))
    assert len(take)==mask.bit_count() and np.all(z['y'][take]==NA)
    zz={k:(v[take] if k in ('x','o','i','g','y','v','age') else v) for k,v in z.items()}
    scores={m:N['predict'](zz,m,self.source.bank[m],self.source.teacher) for m in MODES if m in self.source.bank}
    teachers={(1,side),(2,side)}
    if actual==side and actual_open:teachers.add((0,side))
    routes=[(k,origin) for k in LANES for origin in ('own','peer') if (k[:2] if origin=='own' else k[2:]) in teachers]
    # Apply the original request selection at the actual observation event.
    actions={k:int(v[0]) for k,v in policies(zz,scores,self.source.gates).items()};adv={};adva={}
    for lane in routes:
     self.lanes[lane]+=len(take)
     st=self.banks.get(lane)
     if st is not None:
      adv[lane]={m:N['predict'](zz,m,st.banks[m],st.teacher_bank) for m in MODES};adva[lane]={k:int(v[0]) for k,v in policies(zz,adv[lane],st.gates).items()};self.state_reads+=len(take)
    for pos,a in enumerate(zz['age']):
     ident=(trade,side,int(a));assert ident not in self.events
     self.events[ident]=dict(fill=f,event=j,actual=actual,actual_open=bool(actual_open),x=ro(zz['x'][pos].copy()),g=int(zz['g'][pos]),v=int(zz['v'][pos]),scores={m:float(v[pos]) for m,v in scores.items()},actions=actions,routes=frozenset(routes),advisory={k:{m:float(v[pos]) for m,v in sc.items()} for k,sc in adv.items()},advisory_actions=adva);self.ages[int(a)]+=1
   return 1
  except Exception as e:self.error=repr(e);return 0
 def connect(self,parent):
  assert self.error is None,self.error
  assert api(self.lib,'hg_h06r4n_count',[P],C.c_int64)(self.handle)==self.calls
  return NativeHypothesis(self,parent)

def event_requests(z,rows,expected,lane=None):
 """Earliest original event selection before book's reference boundary.
 No future endpoint participates in event-time selection. At maturity the
 original reference cutoff is applied, just as in original feature().
 """
 out={'reference':z['r'].copy()};r=int(z['r'][0])
 for name in expected:
  if name=='reference':continue
  hits=[(e['actions'] if lane is None else e['advisory_actions'][lane])[name] for e in rows]
  hits=[a for a in hits if a>0 and (r<=0 or a<r)];out[name]=np.array([min(hits) if hits else r],'i4')
  np.testing.assert_array_equal(out[name],expected[name])
 return out

class NativeHypothesis:
 def __init__(self,live,parent):
  self.live=live;self.source=live.source;self.q=parent.q;self.gap=parent.gap;self.cutoff=parent.cutoff;self.histories={k:[] for k in parent.histories};self.cache={};self.missing=Counter();self.stats=Counter();self.score_totals={};self.native_score_totals={};self._reference_cache={};self.stats['native_callbacks']=live.calls;self.stats['landmarks_observed']=len(live.events)
  for identity,p in parent.cache.items():
   if p is None:self.cache[identity]=None;self.missing['parent_unavailable']+=1;continue
   trade,book,side=identity;f=p['fill'];r=p['requests']['reference'];front=int(np.searchsorted(self.q['t'],self.q['t'][f]+32000,side='right'));ready=max(front,p['ready'])
   if ready>=self.cutoff:self.cache[identity]=None;self.missing['not_mature_32s']+=1;continue
   q=self.q[:ready+1];gap=self.gap[:ready+1];z,_=N['feature'](q,np.array([f],'i4'),np.array([side],'i1'),np.array([r],'i4'));rows=[];keep=[]
   if book==0 and r<=0:self.stats['actual_no_quote_request']+=1
   for i,a in enumerate(z['age']):
    e=live.events[trade,side,int(a)];assert e['event']==f+int(z['o'][i]) and e['fill']==f and e['g']==z['g'][i] and e['v']==z['v'][i]
    np.testing.assert_array_equal(e['x'],z['x'][i]);assert e['event']<ready
    if book==0:
     assert e['actual']==side
     if not e['actual_open']:
      assert r<=0,('4N actual quote boundary disagrees',identity,r,e['event'],f,p['observed_exit'])
      self.stats['censored_post_timer_landmarks']+=1;continue
    rows.append(e);keep.append(i)
   for k in ('x','o','i','g','y','v','age'):z[k]=z[k][np.asarray(keep,'i4')]
   if rows:z['x']=ro(np.stack([e['x'] for e in rows]))
   else:self.missing['no_pre_reference_landmark']+=1
   # Reference is the genuine Actual order request or independent virtual extremum;
   # only changed requests are hypothetical executable alternatives.
   ref=p['grades']['reference'];rc=np.asarray(ref['cash'],'i8');rk=np.asarray(ref['known'],bool);s=z['s'];off=z['o'];num=len(off);sign=-1 if book==2 else 1
   vals=[];known=[];damage=[]
   for li,lat in enumerate(LAT):
    v,k,ex=H['grade'](q,gap,np.full(num,f,'i4'),np.full(num,side,'i1'),off,lat);vals.append(v);known.append(k&rk[li]);damage.append((sign*rc[li]>0)&(sign*v<=0))
   vv=np.column_stack(vals);z['joint']=np.logical_and.reduce(known);z['delta']=np.min(sign*(vv-rc[None,:]),axis=1).astype('f4');z['damage']=np.logical_or.reduce(damage);z['ready']=np.array([ready],'i4');z['refcash']=rc[None,:];z['refknown']=rk[None,:];z['refexit']=ref['exit'][None,:]
   observed_scores={m:np.asarray([e['scores'][m] for e in rows],'f4') for m in MODES if m in live.source.bank};expected=policies(z,observed_scores,live.source.gates);req=event_requests(z,rows,expected);graded={};grade_cache={}
   for name,rr in self.source.requests(z).items():
    np.testing.assert_array_equal(req[name],rr);self.stats['batch_request_comparisons']+=1
   for name,rr in req.items():
    # The original grader consumes observed-event-derived requests.
    k=int(rr[0]);grade=grade_cache.get(k)
    if grade is None:grade_cache[k]=grade=self.grade(z,rr)
    graded[name]=grade
    for li,lat in enumerate(LAT):
     # This is an exact source scoring callable with native endpoint witnesses.
     sc=score_native(z,rr,grade,lat);assert sc['n']==1;self.stats['score_calls']+=1
     self.score_totals.setdefault((book,side,name,lat),Counter()).update(sc)
    self.stats['request_grade_links']+=1
   self.cache[identity]=dict(identity=identity,book=book,side=side,fill=f,ready=ready,observed_signed_cash=p['observed_signed_cash'],observed_exit=p['observed_exit'],actual_request=book==0 and r>0,virtual_endpoint=book!=0,z=MappingProxyType({k:ro(v) for k,v in z.items()}),rows=tuple(rows),requests=MappingProxyType(req),grades=MappingProxyType(graded),source_only=True)
   self.stats['matured_paths']+=1;self.stats['matured_landmarks']+=len(rows);self.stats['exact_feature_coordinates']+=32*len(rows);self.stats['unknown_target_rows']+=int((~z['joint']).sum())
  for key,rows in parent.histories.items():
   for ident,a,b,ready in rows:
    def get(p):return None if p is None else self.cache.get((int(p['evidence'][0]),p['book'],p['side']))
    x,y=get(a),get(b)
    if x is None or (b is not None and y is None):continue
    rr=max(ready,x['ready'],y['ready'] if y else -1);assert rr<self.cutoff
    self.histories[key].append((ident,x,y,rr))
  self.stats['lanes']=sum(bool(v) for v in self.histories.values());self.stats['recipient_origins']=sum(bool(self.origin_rows(k,o)) for k in self.histories for o in ('own','peer') if o=='own' or k[2]>=0)
  # Real recipient-origin native state scores are consumed after maturity,
  # not simply counted at the callback boundary.
  self.native_advisory={}
  for lane,st in live.banks.items():
   key,origin=lane
   for p in self.origin_rows(key,origin):
    z=p['z'];sc={m:np.asarray([e['advisory'][lane][m] for e in p['rows']],'f4') for m in MODES};req=event_requests(z,p['rows'],policies(z,sc,st.gates),lane);cache={};grades={}
    for k,r in req.items():
     j=int(r[0]);g=cache.get(j)
     if g is None:cache[j]=g=self.grade(z,r)
     grades[k]=g
     for lat in LAT:
      sc0=score_native(z,r,g,lat);self.native_score_totals.setdefault((lane,k,lat),Counter()).update(sc0)
    self.native_advisory[lane,p['identity']]=grades;self.stats['native_state_matured_paths']+=1
 def read(self,key,cutoff):
  if key not in self.histories or not 0<cutoff<=self.cutoff:raise ValueError('4N lane/frontier')
  return tuple(x for x in self.histories[key] if x[-1]<cutoff)
 def origin_rows(self,key,origin):
  t=lane_teacher(key,origin);unique={}
  for ident,a,b,ready in self.read(key,self.cutoff):
   p=a if origin=='own' else b
   if p is not None:
    assert (p['book'],p['side'])==t;unique[p['identity']]=p
  return sorted(unique.values(),key=lambda p:(p['fill'],p['identity']))
 def grade(self,z,req):
  cash=[];known=[];ends=[]
  for li,lat in enumerate(LAT):
   v,k,e=H['grade'](self.q,self.gap,z['f'],z['s'],req,lat);same=req==z['r'];v=np.where(same,z['refcash'][:,li],v);k=np.where(same,z['refknown'][:,li],k);e=np.where(same,z['refexit'][:,li],e);cash.append(np.where(k,v,0));known.append(k);ends.append(np.where(k,e,-1))
  out=dict(cash=ro(np.column_stack(cash)),known=ro(np.column_stack(known)),exit=ro(np.column_stack(ends)))
  assert np.all(out['exit'][out['known']]<=np.broadcast_to(z['ready'][:,None],out['known'].shape)[out['known']]);return out
 def fold(self,key,origin,next_month):return FoldBinding(self,key,origin,next_month)
 def reference_inputs(self,key,origin,cutoff,peer=False):
  """Exact original source sample, causal mature rows only; never native cash.
  Source indices and original side remain unchanged. Separate reference teacher
  population and schedule economic population are retained.
  """
  if not 0<cutoff<=self.cutoff or origin not in ('source',*CF):raise ValueError('4N source frontier/population')
  t=lane_teacher(key,'peer' if peer else 'own');ck=(origin,cutoff,t[1])
  if ck not in self._reference_cache:
   z=self.source.sample(origin);q=self.q[:cutoff];front=np.searchsorted(q['t'],z['t']+32000,side='right');take=(front<cutoff)&(z['s']==t[1]);ii=take[z['i']];path_idx=np.flatnonzero(take);index_map=np.full(len(take),-1,'i4');index_map[path_idx]=np.arange(len(path_idx));out={}
   for k in ('f','s','r','t','indices'):out[k]=ro(np.asarray(z[k][take]).copy())
   for k in ('x','o','g','y','v','age','joint','delta','damage'):
    if k in z:out[k]=ro(np.asarray(z[k][ii]).copy())
   out['i']=ro(index_map[z['i'][ii]]);out['ready']=ro(front[take].astype('i4'));self._reference_cache[ck]=MappingProxyType(out)
  return dict(recipient=key,teacher=t,origin=origin,reference_only=True,inputs=self._reference_cache[ck])
 def score_rows(self):
  return tuple(dict(book=b,side=s,policy=p,lat=lat,**dict(row)) for (b,s,p,lat),row in self.score_totals.items())
 def native_score_rows(self):
  return tuple(dict(recipient=lane[0],origin=lane[1],policy=p,lat=lat,**dict(row)) for (lane,p,lat),row in self.native_score_totals.items())
 def receipt(self):return dict(self.stats,missing=dict(self.missing),landmark_clocks=len(self.live.ages),native_state_reads=self.live.state_reads,source_policy_score_rows=len(self.score_totals),native_policy_score_rows=len(self.native_score_totals),fit_called=False,authority_changed=False)

def ref_as_row(z):return dict(cash=z['refcash'],known=z['refknown'],exit=z['refexit'])

def concatenate(paths):
 out={k:[] for k in paths[0]['z']};offset=0
 for p in paths:
  z=p['z']
  for k,v in z.items():out[k].append(v+offset if k=='i' else v)
  offset+=len(z['f'])
 return {k:ro(np.concatenate(v)) for k,v in out.items()}

class FoldBinding:
 """Original 35/30/35 chronological split, per-recipient independent learner.
 Native Max Loss uses signed adverse objective; original feature/teacher label
 semantics are unchanged. No reference coefficients are installed as native.
 """
 def __init__(self,receiver,key,origin,next_month):
  if next_month!=receiver.source.month+1:raise ValueError('4N earlier-month fold required')
  self.receiver=receiver;self.teacher=lane_teacher(key,origin);self.identity=StateIdentity(key,origin,self.teacher,next_month,next_month-1,receiver.cutoff);self.z=concatenate(receiver.origin_rows(key,origin));self.complete=receiver.cutoff==len(receiver.source.q)-1
  days=np.unique(receiver.source.sample(CF[0])['t']//86400000);self.early=int(days[int(.35*len(days))]*86400000);self.cut=int(days[int(.65*len(days))]*86400000);z=self.z;self.fit_mask=ro((z['t']>=self.early)&(z['t']+32000<self.cut)&(receiver.q['t'][z['ready']]<self.cut));self.cal=ro(z['t']>=self.cut);self.teacher_mask=ro(receiver.q['t'][z['ready']]<self.early);assert not (self.fit_mask&self.cal).any()
  # Teacher's original cutoff and masks, plus native received-maturity exclusion.
  self.teacher_z={k:v for k,v in z.items()};self.teacher_z['y']=ro(np.where(self.teacher_mask[z['i'],None],z['y'],NA));signature(N['teacher']).bind(self.teacher_z,self.early)
  self.teacher_jobs=[];self.economic_jobs=[]
  for g in range(3*self.teacher[1],3*self.teacher[1]+3):
   j=np.flatnonzero((self.teacher_z['t'][self.teacher_z['i']]+32000<self.early)&(self.teacher_z['g']==g)&(self.teacher_z['y'][:,0]!=NA));j=j if len(j)<=40000 else np.random.default_rng(4200+g).choice(j,40000,False);x=N['base'](self.teacher_z['x'][j],'dehv');y=N['target'](self.teacher_z)[j];signature(hh.ridge).bind(x,y);assert np.isfinite(x).all();self.teacher_jobs.append((g,len(j),x.shape[1],y.shape[1]))
  for mode in MODES:
   signature(N['train']).bind(z,self.fit_mask,mode,{});signature(N['predict']).bind(z,mode,{},{});signature(N['decide']).bind(z,np.empty(len(z['i']),'f4'),None,'profit')
   if mode=='teacher_dehv':continue
   for g in range(3*self.teacher[1],3*self.teacher[1]+3):
    j=np.flatnonzero(self.fit_mask[z['i']]&z['joint']&(z['g']==g));j=j if len(j)<=40000 else np.random.default_rng(4290+g).choice(j,40000,False);x=N['design'](z,j,mode,{});y=np.column_stack([z['delta'][j].clip(-1500,1500)-(20 if g%3==2 else 100)*z['damage'][j],z['damage'][j]]).astype('f4');signature(hh.ridge).bind(x,y);assert np.isfinite(x).all();self.economic_jobs.append((mode,g,len(j),x.shape[1],y.shape[1]))
  self.teacher_dehv_waits_for_native_teacher=True
 def fit(self,*,training_authorized=False):
  if training_authorized is not True:raise PermissionError('Triple Ledger training locked')
  if not self.complete:raise ValueError('4N unrestricted native prior month required')
  tc={k:ro(v) for k,v in N['teacher'](self.teacher_z,self.early).items()};banks={m:MappingProxyType({g:ro(w) for g,w in N['train'](self.z,self.fit_mask,m,tc).items()}) for m in MODES};gates={};rows=[];z=self.z;sign=-1 if self.teacher[0]==2 else 1
  for mode in MODES:
   p=N['predict'](z,mode,banks[mode],tc)
   for role in ROLES:
    key=mode+'_'+role;best=0;gates[key]=None
    for th in (0,10,25,50):
     rr=N['decide'](z,p,th,role);g=self.receiver.grade(z,rr);sc=[]
     # Exact original score function, using native outcome witnesses and calibration mask.
     for li,lat in enumerate(LAT):
      sc.append(score_native(z,rr,g,lat,self.cal,sign))
     v=min(x['delta_cents'] for x in sc);lost=max(x['lost_known'] for x in sc)
     if v>best and lost==0 and sc[0]['changed']>=30:best=v;gates[key]=th
  state=HypothesisState(self.identity,MappingProxyType(tc),MappingProxyType(banks),MappingProxyType(gates));validate_state(state,self.identity.decision_month);return state
