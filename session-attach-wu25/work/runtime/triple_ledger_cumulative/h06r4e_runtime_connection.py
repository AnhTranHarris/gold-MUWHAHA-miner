"""Matured 4E forecast consumers, reference domain and locked prior-statistic bindings.
No 4E policy or learned authority is introduced. Native endpoints remain separate
from the conditional paired immediate/future execution labels.
"""
from h06r4e_event_connection import *
from h06r4e_source import population,CONFIGS
from functools import lru_cache

LOSS=C.CDLL(str(W/'h06r4e_loss_objective.so'));LOSS.atlas_loss.argtypes=[P,I,P,P,P,I,P,P];LOSS.atlas_loss.restype=None

def objective_source(q,gap,f,s,sign):
 if sign==1:return A['native'](q,gap,f,s)
 if sign!=-1:raise ValueError('invalid objective sign')
 a=np.zeros((len(KEYS),len(COL)),'i8');o=np.zeros((len(AGES),2),'i8');f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');LOSS.atlas_loss(ptr(q),len(q),ptr(gap),ptr(f),ptr(s),len(f),ptr(a),ptr(o));return a,o

@lru_cache(maxsize=9)
def previous_loss_source(month):
 if not 1<=month<=9:raise ValueError('invalid source month')
 q=raw(month);f,s=population(month,'source',q);a,o=objective_source(q,gaps(q),f,s,-1);return readonly(a)

class CompleteAtlasEvent(AtlasEvent):
 def __init__(self,lib,h,month,cutoff,states=None,received=None):
  super().__init__(lib,h,month,cutoff,states,received=received)
  # A destructive-path specialist's native target and historical contextual
  # source teacher must have matching orientation. Never relabel a positive
  # count as a loss count, since zeros are possible. Recompute exact labels.
  for k,st in self.states.items():
   if st.stats is not None and st.identity.teacher[0]==2:
    self.native_banks[k]=forecast_table(table_from_stats(st.stats),table_from_stats(previous_loss_source(month-1)))

class AtlasReference:
 """Five original, separate forensic/schedule populations; strictly mature reads."""
 def __init__(self,month,cutoff,bank):
  self.month=month;self.full=raw(month);assert 0<cutoff<=len(self.full);self.cutoff=cutoff;self.q=self.full[:cutoff];self.gap=gaps(self.q);self.bank=bank;self.cache={};self.populations={};self.bindings={}
 def block(self,c,side,cutoff,sign=1):
  if c not in CONFIGS or side not in (0,1) or not 0<cutoff<=self.cutoff:raise ValueError('4E reference frontier')
  ck=(c,side,cutoff,sign)
  if ck in self.cache:return self.cache[ck]
  if c not in self.populations:self.populations[c]=population(self.month,c,self.full)
  f,s=self.populations[c];ready=np.searchsorted(self.full['t'],self.full['t'][f]+30000,side='right');ii=np.flatnonzero((s==side)&(ready<cutoff));f,s,ready=f[ii],s[ii],ready[ii];assert (ready<cutoff).all()
  a,o=objective_source(self.q[:cutoff],self.gap[:cutoff],f,s,sign)
  assert int(o[:,0].sum())==6*len(f)
  out=MappingProxyType(dict(population=c,side=side,sign=sign,indices=readonly(ii),ready=readonly(ready),statistics=readonly(a),coverage=readonly(o),reference_only=True))
  self.cache[ck]=out;return out
 def consume(self,states):
  c=Counter()
  for k,st in states.items():
   t=st.identity.teacher;sg=-1 if t[0]==2 else 1
   for pop in CONFIGS:
    v=self.block(pop,t[1],self.cutoff);obj=self.block(pop,t[1],self.cutoff,sg);assert np.array_equal(v['indices'],obj['indices'])
    self.bindings[k,pop]=dict(recipient=k,teacher=t,signed=v,objective=obj,forecast_scores=score_rows(v['statistics'],self.bank));c.update(bindings=1,paths=len(v['indices']),nonempty_bindings=int(len(v['indices'])>0),eligible=int(v['statistics'][:,0].sum()),known=int(v['statistics'][:,1].sum()))
  return dict(c,unique_source_blocks=len(self.cache),fit_called=False)

class AtlasFold:
 """4E has no solver; original previous-month sufficient-statistic predictor.
 This fold binds original predict() without creating or installing native state.
 """
 def __init__(self,receiver,lane,origin,next_month):
  r=receiver;key=(lane,origin);t=lane_teacher(lane,origin)
  if next_month!=r.live.month+1 or not 2<=next_month<=9:raise ValueError('4E original previous-month chronology')
  self.identity=AtlasIdentity(lane,origin,t,next_month,next_month-1,r.live.cutoff);self.complete=r.live.cutoff==len(raw(r.live.month));self.stats=r.recipient_stats[key][1];self.sign=-1 if t[0]==2 else 1
  self.previous=table_from_stats(self.stats);self.source=pd.read_csv(D/f'atlas_{r.live.month}.csv');self.source=self.source[self.source.config=='source'] if self.sign==1 else table_from_stats(previous_loss_source(r.live.month)) if self.complete else None
  # Bind the exact original function and input schema, no call creating a
  # native forecast bank. A bounded fold cannot be published as complete.
  for prefix,data in [('actual',self.previous),('ledger',self.source)]:
   if data is not None:
    x=BASE.copy()
    for c in COL:x[c]=np.nan
    signature(T['predict']).bind(data,x,prefix)
  self.arguments=MappingProxyType(dict(original_predict=T['predict'],prior_native=self.previous,prior_source=self.source,sign=self.sign,complete=self.complete,identity=self.identity))
 def fit(self):raise PermissionError('4E native statistic-bank publication/training is locked')

def sparse(a):
 ix=np.flatnonzero(a[:,0]);return readonly(ix),readonly(a[ix])
def merge_sparse(a,b):
 ix,v=b;a[ix]+=v

class AtlasReceiver:
 def __init__(self,parent,live):
  self.parent=parent;self.live=live;self.stats=Counter();self.cache={};self.recipient_stats={};self.rows=[];self.native_rows=[];self.cohorts={};self.reference=AtlasReference(live.month,live.cutoff,live.bank)
  assert live.journal is not None
  for ident,p in parent.cache.items():
   if p is None:self.cache[ident]=None;self.stats['unavailable_paths']+=1;continue
   trade,book,side=ident;ready=int(p['ready']);f=int(p['fill']);assert ready<live.cutoff and (book,side)==(p['book'],p['side'])
   # The original forensic atlas includes conditional post-reference paths.
   # The native observation-domain bank stops at the book's own witnessed
   # boundary. Actual paired labels remain counterfactual, not realized cash.
   if book==0:
    include=lambda e:e['actual']==side and e['actual_open']
   else:
    gr=p['grades']['reference'];ex=int(np.asarray(gr['exit']).reshape(-1)[0]);known=bool(np.asarray(gr['known']).reshape(-1)[0]);include=lambda e:known and e['event']<=ex
   allstats,allobs=live.path_stats(trade,side,ready,lambda e:True);signed,obs=live.path_stats(trade,side,ready,include);sign=-1 if book==2 else 1;obj,_=live.path_stats(trade,side,ready,include,sign)
   self.stats.update(paths=1,forensic_eligible=int(allstats[:,0].sum()),eligible=int(signed[:,0].sum()),known=int(signed[:,1].sum()),censored_landmarks=int(allobs[:,1].sum()-obs[:,1].sum()),zero_landmark_paths=int(obs[:,1].sum()==0))
   # Score directly from the forecasts recorded at the original event, not
   # from a reconstructed prediction that can access the mature labels.
   events=tuple(e for ai in range(len(AGES)) if (e:=live.events.get((trade,side,ai))) is not None and e['event']<ready and include(e))
   self.cache[ident]=MappingProxyType(dict(identity=ident,book=book,side=side,fill=f,ready=ready,signed=sparse(signed),objective=sparse(obj),forensic=sparse(allstats),coverage=readonly(obs),events=events,observed_signed_cash=p['observed_signed_cash'],observed_exit=p['observed_exit']))
 def consume(self):
  live=self.live;origins=set()
  for k,st in live.states.items():
   lane,origin=k;teacher=st.identity.teacher;ps=[self.cache[p['identity']] for p in self.parent.origin_rows(lane,origin,min(live.cutoff,self.parent.cutoff)) if self.cache.get(p['identity']) is not None]
   assert all((p['book'],p['side'])==teacher and p['ready']<live.cutoff for p in ps)
   signed=np.zeros((len(KEYS),len(COL)),'i8');obj=signed.copy();forensic=signed.copy();observed_forecasts=np.zeros((len(KEYS),len(MODELS),len(TARGETS)),'f8');observed_native=observed_forecasts.copy();seen=set();native_seen=set();direct=np.zeros((len(MODELS),len(TARGETS)),'f8');native_direct=direct.copy();den=np.zeros(len(TARGETS),'i8');native_den=den.copy()
   for p in ps:
    merge_sparse(signed,p['signed']);merge_sparse(obj,p['objective']);merge_sparse(forensic,p['forensic']);trade,book,side=p['identity'];sign=-1 if book==2 else 1
    for ev in p['events']:
     for i,(hz,lat) in enumerate(ev['eligible']):
      kk=KEY_INDEX[(*ev['key'],hz,lat)];w=live.journal.get((trade,side,ev['age'],hz,lat));known=w is not None and w[2]<p['ready'];now,later=(w[3],w[4]) if known else (0,0);d=later-now
      if ev['forecast'] is not None:
       pp=ev['forecast'][i];assert kk not in seen or np.array_equal(observed_forecasts[kk],pp);observed_forecasts[kk]=pp;seen.add(kk)
       targets=np.array([d,later>0,d>25,d<-25,known],dtype='f8');mask=np.array([known]*4+[True]);direct+=((pp-targets)**2)*mask;den+=mask;self.stats['forecast_event_grade_links']+=1
      pp=ev['native'].get(k)
      if pp is not None:
       pp=pp[i];assert kk not in native_seen or np.array_equal(observed_native[kk],pp);observed_native[kk]=pp;native_seen.add(kk)
       targets=np.array([sign*d,sign*later>0,sign*d>25,sign*d<-25,known],dtype='f8');mask=np.array([known]*4+[True]);native_direct+=((pp-targets)**2)*mask;native_den+=mask
      else:self.stats['native_forecast_unavailable']+=1
   self.recipient_stats[k]=(readonly(signed),readonly(obj));origins.add(k)
   if live.bank is not None:
    assert set(np.flatnonzero(signed[:,0]))==seen
    rows=score_rows(signed,observed_forecasts)
    for i,row in enumerate(rows):mi,ti=divmod(i,len(TARGETS));assert np.isclose(row['sse'],direct[mi,ti],rtol=1e-12,atol=1e-7) and row['denominator']==den[ti]
   else:rows=score_rows(signed,None)
   self.rows.extend(dict(recipient=k,teacher=teacher,domain='frozen_reference',**r) for r in rows)
   if live.native_banks[k] is not None:
    assert set(np.flatnonzero(obj[:,0]))==native_seen;nr=score_rows(obj,observed_native)
    for i,r in enumerate(nr):mi,ti=divmod(i,len(TARGETS));assert np.isclose(r['sse'],native_direct[mi,ti],rtol=1e-12,atol=1e-7) and r['denominator']==native_den[ti]
   else:nr=score_rows(obj,None)
   self.native_rows.extend(dict(recipient=k,teacher=teacher,domain='native_objective',**r) for r in nr)
   self.cohorts[k]=dict(signed=table_from_stats(signed).to_dict('records'),objective=table_from_stats(obj).to_dict('records'),forensic=table_from_stats(forensic).to_dict('records'))
   self.stats.update(recipient_paths=len(ps),scalar_forecast_checks=len(rows),native_score_rows=len(nr),cohort_rows=len(self.cohorts[k]['signed']))
  self.stats.update(lanes=len({k[0] for k in origins}),recipient_origins=len(origins),score_rows=len(self.rows))
  return dict(self.stats,fit_called=False,authority_changed=False)
 def fold(self,lane,origin,next_month):return AtlasFold(self,lane,origin,next_month)
