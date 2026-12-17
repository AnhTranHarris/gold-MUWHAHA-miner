"""4O: full original 4N hypothesis transfer, with its native recipient/forensic
atlas and original score consumer. Frozen reference and native independent state
are distinct. No learning step or execution authority is introduced by 4O.
"""
from collections import Counter
from types import MappingProxyType
import numpy as np
from h06r4o_source import FullHypothesisSource,D,W,N,MODES,ROLES,AGES,NA,LAT,CF,immutable_npz,ro
from h06r4n_event_connection import lane_teacher,score_native,concatenate,event_requests,policies
from h06r4x_runtime_connection import scalar_score

def atlas_scalar(z,m,c):
 """Independent scalar grouping of the original 4O cohort definition."""
 groups={}
 for j,(x,y,v,g,a) in enumerate(zip(z['x'],z['y'],z['v'],z['g'],z['age'])):
  g=int(g);v=int(v);a=int(a);p=int(x[13]>=.5);vel=int((x[29] if g%3==2 else x[28])>=.10);key=(a,g,p,vel)
  t=groups.setdefault(key,Counter());t['n']+=1
  if y[0]!=NA:
   t.update(complete=1,recover=int(y[0]>0),opposite_only=int(y[0]<=0 and y[1]>0),gain25=int(y[0]>=v+25),adverse50=int(y[2]<=v-50),best_delta=int(y[0])-v)
 fields=('n','complete','recover','opposite_only','gain25','adverse50','best_delta')
 return [dict(month=m,config=c,age_ms=AGES[a],group=g,pressure=p,velocity=vel,**{k:t[k] for k in fields}) for (a,g,p,vel),t in sorted(groups.items())]

def full_policy_names(req):return tuple(k for k in req if not k.endswith('_shadow'))
def check_combined(req):
 r=req['reference']
 for mode in MODES:
  if mode+'_combined' not in req:continue
  a,b=req[mode+'_profit'],req[mode+'_loss'];np.testing.assert_array_equal(req[mode+'_combined'],np.where(a==r,b,np.where(b==r,a,np.minimum(a,b))))

class FullHypothesisTransfer:
 def __init__(self,hypothesis):
  self.parent=hypothesis;self.source=FullHypothesisSource(hypothesis.source);self.q=hypothesis.q;self.cutoff=hypothesis.cutoff;self.cache={};self.histories={k:[] for k in hypothesis.histories};self.score_records=[];self.atlas_records=[];self.state_score_records=[];self.source_stats=Counter();self.stats=Counter();self._source_receipts={};self.source_summaries={};self.source_routes={}
  for identity,p in hypothesis.cache.items():
   if p is None:self.cache[identity]=None;self.stats['unavailable_paths']+=1;continue
   z=p['z'];assert int(z['ready'][0])==p['ready']<self.cutoff
   # Consume the actual 4N event-derived requests and matured original grades;
   # do not compute a new forecast from later labels.
   req=MappingProxyType({k:p['requests'][k] for k in full_policy_names(p['requests'])});check_combined(req)
   grades=MappingProxyType({k:p['grades'][k] for k in req})
   for name,rr in req.items():
    off=int(rr[0]);ref=int(req['reference'][0]);g=grades[name];assert np.all(g['exit'][g['known']]<=p['ready']);assert (g['exit'][~g['known']]==-1).all()
    if off!=ref:
     assert off in z['o'] and any(e['event']==p['fill']+off for e in p['rows']);self.stats['changed_policy_requests']+=1
    self.stats['event_grade_links']+=1;self.stats['known_grade_coordinates']+=int(g['known'].sum());self.stats['unknown_grade_coordinates']+=int((~g['known']).sum())
   self.cache[identity]=MappingProxyType(dict(p,requests=req,grades=grades,provenance='native_4n_event_requests_and_matured_grades',reference_only=True))
   self.stats['matured_paths']+=1;self.stats['landmarks']+=len(z['i']);self.stats['zero_landmark_paths']+=int(len(z['i'])==0)
  assert len(self.cache)==self.stats['unavailable_paths']+self.stats['matured_paths']
  for key,rows in hypothesis.histories.items():
   for ident,a,b,ready in rows:
    x=self.cache[a['identity']];y=None if b is None else self.cache[b['identity']];assert x is not None and (b is None or y is not None)
    assert max(x['ready'],y['ready'] if y is not None else -1)<=ready<self.cutoff
    self.histories[key].append((ident,x,y,ready))
 def read(self,key,cutoff):
  if key not in self.histories or not 0<cutoff<=self.cutoff:raise ValueError('4O recipient/frontier')
  return tuple(x for x in self.histories[key] if x[-1]<cutoff)
 def origin_rows(self,key,origin,cutoff):
  t=lane_teacher(key,origin);out={}
  for _,a,b,_ in self.read(key,cutoff):
   p=a if origin=='own' else b
   if p is not None:assert (p['book'],p['side'])==t;out[p['identity']]=p
  return sorted(out.values(),key=lambda p:(p['fill'],p['identity']))
 def source_read(self,key,origin,population,cutoff):
  if not 0<cutoff<=self.cutoff:raise ValueError('4O source recipient frontier')
  t=lane_teacher(key,origin)
  for z in self.source.blocks(population,cutoff,t[1]):
   yield dict(recipient=key,teacher=t,origin=origin,population=population,**z)
 def _score(self,key,origin,ps,z,req,grades,domain):
  sign=-1 if lane_teacher(key,origin)[0]==2 else 1
  out=[]
  for name,rr in req.items():
   g=grades[name]
   for li,lat in enumerate(LAT):
    both=[]
    for sg in (1,sign):
     s=score_native(z,rr,g,lat,sign=sg);want=scalar_score(sg*g['cash'][:,li],g['known'][:,li],sg*z['refcash'][:,li],z['refknown'][:,li],z['r'],rr);assert s==want
     self.stats['scalar_score_checks']+=len(want);both.append(s)
    out.append(dict(recipient=key,origin=origin,teacher=lane_teacher(key,origin),domain=domain,policy=name,latency=lat,signed_cash=both[0],objective=both[1],reference_only=True))
  return out
 def capture(self,*,verify_source=False):
  lanes=set();origins=set()
  for key in self.histories:
   for ident,a,b,ready in self.read(key,self.cutoff):
    assert not any(r[0] is ident for r in self.read(key,ready));self.stats['premature_reads_rejected']+=1
   for origin in ('own','peer'):
    if origin=='peer' and key[2]<0:continue
    ps=self.origin_rows(key,origin,self.cutoff)
    if not ps:continue
    lanes.add(key);origins.add((key,origin));self.stats['recipient_paths']+=len(ps);z=concatenate(ps);c='native '+str(key)+' '+origin
    # Full native 4O cohort atlas, with zero-landmark paths retained in scores.
    rows=N['atlas'](z,self.source.month,c);assert rows==atlas_scalar(z,self.source.month,c);self.stats['atlas_scalar_checks']+=len(z['i']);self.atlas_records.extend(dict(row,recipient=key,origin=origin,teacher=lane_teacher(key,origin),reference_only=True) for row in rows)
    names=tuple(ps[0]['requests']);assert all(tuple(p['requests'])==names for p in ps)
    req={k:ro(np.concatenate([p['requests'][k] for p in ps])) for k in names};check_combined(req)
    grades={k:{f:ro(np.concatenate([p['grades'][k][f] for p in ps])) for f in ('cash','known','exit')} for k in names};self.score_records.extend(self._score(key,origin,ps,z,req,grades,'frozen_source_reference'))
    lane=(key,origin);st=self.parent.live.banks.get(lane)
    if st is not None:
     # Transfer already-event-derived native advisory requests and consumed
     # mature grades, without introducing any model or recalibration.
     all_req=[];all_grades=[]
     for p in ps:
      zz=p['z'];sc={m:np.asarray([e['advisory'][lane][m] for e in p['rows']],'f4') for m in MODES};rr=event_requests(zz,p['rows'],policies(zz,sc,st.gates),lane);all_req.append({k:rr[k] for k in full_policy_names(rr)});all_grades.append(self.parent.native_advisory[lane,p['identity']]);self.stats['native_state_paths']+=1
     names=tuple(all_req[0]);r={k:ro(np.concatenate([v[k] for v in all_req])) for k in names};check_combined(r);g={k:{f:ro(np.concatenate([v[k][f] for v in all_grades])) for f in ('cash','known','exit')} for k in names};self.state_score_records.extend(self._score(key,origin,ps,z,r,g,'independent_native_advisory'))
    if verify_source:
     for pop in ('source',*CF):
      t=lane_teacher(key,origin);ck=(pop,t[1],self.cutoff)
      if ck not in self._source_receipts:
       counts=Counter();last=set();atlas_totals={};score_totals={};arch=immutable_npz(D/f'changed_decisions_{self.source.month}.npz');f,s,ref,ix=self.source.population(pop)
       # Read the entire mature prefix population (not 4N's sample).
       for b in self.source_read(key,origin,pop,self.cutoff):
        x=b['inputs'];assert b['reference_only'] and (x['s']==t[1]).all() and (b['ready']<self.cutoff).all();assert not last.intersection(b['indices']);last.update(map(int,b['indices']));assert list(b['atlas'])==atlas_scalar(x,self.source.month,pop)
        for a in b['atlas']:
         ak=tuple(a[k] for k in ('age_ms','group','pressure','velocity'));atlas_totals.setdefault(ak,Counter()).update({k:v for k,v in a.items() if k in ('n','complete','recover','opposite_only','gain25','adverse50','best_delta')})
        for name,rr in b['requests'].items():
         if pop!='source':
          np.testing.assert_array_equal(rr,arch.get(pop+'_'+name,ref)[b['indices']]);counts['request_checks']+=len(rr)
          g=b['grades'][name];base=b['grades']['reference'];zz=dict(x,refcash=base['cash'],refknown=base['known'],refexit=base['exit'])
          for li,lat in enumerate(LAT):
           sc=score_native(zz,rr,g,lat);assert sc==scalar_score(g['cash'][:,li],g['known'][:,li],base['cash'][:,li],base['known'][:,li],x['r'],rr);score_totals.setdefault((name,lat),Counter()).update(sc);counts['score_checks']+=len(sc)
        counts['paths']+=len(x['f']);counts['landmarks']+=len(x['i'])
       ready=np.searchsorted(self.q['t'],self.source.q['t'][f]+32000,side='right');assert last==set(map(int,ix[(ready<self.cutoff)&(s==t[1])]))
       self._source_receipts[ck]=counts
       self.source_summaries[ck]=MappingProxyType(dict(population=pop,side=t[1],frontier=self.cutoff,reference_only=True,atlas=tuple(dict(age_ms=k[0],group=k[1],pressure=k[2],velocity=k[3],**dict(v)) for k,v in sorted(atlas_totals.items())),scores=tuple(dict(policy=k[0],latency=k[1],**dict(v)) for k,v in sorted(score_totals.items()))))
      self.source_routes[key,origin,pop]=ck
      self.source_stats.update(self._source_receipts[ck]);self.stats['source_recipient_bindings']+=1
  self.stats['lanes']=len(lanes);self.stats['recipient_origins']=len(origins)
  self.stats['score_rows']=len(self.score_records);self.stats['atlas_rows']=len(self.atlas_records);self.stats['native_state_score_rows']=len(self.state_score_records)
  return self.receipt()
 def source_summary(self,key,origin,population):
  t=lane_teacher(key,origin);ck=self.source_routes[key,origin,population];assert ck[1]==t[1]
  return dict(recipient=key,teacher=t,origin=origin,**self.source_summaries[ck])
 def receipt(self):return dict(self.stats,source_delivery=dict(self.source_stats),source_unique_blocks=len(self._source_receipts),source_score_rows=sum(len(v['scores']) for v in self.source_summaries.values()),source_atlas_rows=sum(len(v['atlas']) for v in self.source_summaries.values()),fit_called=False,authority_changed=False)

def connect_h06r4o(hypothesis,*,verify_source=False):
 receiver=FullHypothesisTransfer(hypothesis);return receiver,receiver.capture(verify_source=verify_source)
