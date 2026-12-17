"""Isolated source-schedule statistics, reference transport, and guarded folds.
No protected Actual execution or account P&L is asserted here.
"""
import json,ctypes as C
from h06r4e_runtime_connection import *
q=raw(2);f,s=population(2,'R99 broad',q);cutoff=60000;ix=np.flatnonzero((f>22474)&(f<55000));ix=ix[np.linspace(0,len(ix)-1,16,dtype=int)];f=np.ascontiguousarray(f[ix],'i4');s=np.ascontiguousarray(s[ix],'i1');r=np.full(len(f),-1,'i4')
lib=C.CDLL(str(W/'h06r4e_observer_probe.so'));h=api(lib,'create_probe',[],P)();dummy=C.CFUNCTYPE(I,*([I]*9))(lambda *a:1);assert api(lib,'hg_h06r4b_bind',[P,type(dummy),type(dummy)])(h,dummy,dummy)
live=CompleteAtlasEvent(lib,h,2,cutoff)
try:
 assert api(lib,'run_probe',[P,P,I,P,P,P,I])(h,ptr(live.q),cutoff,ptr(f),ptr(s),ptr(r),len(f)),live.error
 report=live.finish([(i,side,int(fill)) for i,fill in enumerate(f) for side in (0,1)])
 parent_cache={};checks=0
 for i,fill in enumerate(f):
  for side in (0,1):
   a,o=objective_source(live.q,live.gap,[fill],[side],-1);b,c=live.path_stats(i,side,cutoff,lambda e:True,-1);np.testing.assert_array_equal(a,b);np.testing.assert_array_equal(o,c);checks+=48
   # Isolated virtual-book test: derive extrema from the observed strict
   # 30s quote path; these are hypothetical test endpoints, never Actual fills.
   end=int(np.searchsorted(live.q['t'],int(live.q['t'][fill])+30000,side='right'));assert end<cutoff
   j=np.arange(fill+1,end);j=j[live.gap[j]==live.gap[fill]]
   if not len(j):continue
   values=np.array([cash(live.q,int(fill),int(k),side) for k in j]);
   for book,pick in [(1,np.argmax(values)),(2,np.argmin(values))]:
    ident=(i,book,side);ex=int(j[pick]);parent_cache[ident]=dict(identity=ident,book=book,side=side,fill=int(fill),ready=end,grades={'reference':{'exit':[ex],'known':[True]}},observed_signed_cash=None,observed_exit=None)
 class SourceOnlyParent:
  cache=parent_cache
  cutoff=60000-1
  def origin_rows(self,lane,origin,cutoff):
   assert cutoff<=self.cutoff
   t=lane_teacher(lane,origin);return [p for p in self.cache.values() if (p['book'],p['side'])==t and p['ready']<cutoff]
 receiver=AtlasReceiver(SourceOnlyParent(),live);result=receiver.consume();assert result['paths']>0 and result['forecast_event_grade_links']>0
 ref=receiver.reference.consume(live.states);assert ref['bindings']==270
 folds=blocked=0
 for lane,origin in live.states:
  plan=receiver.fold(lane,origin,3);assert not plan.complete;folds+=1
  try:plan.fit();raise AssertionError('training lock failed')
  except PermissionError:blocked+=1
 assert folds==blocked==54
 result=dict(status='PASS_ISOLATED_4E_MATURED_PROBE',scope='source-schedule hypothetical virtual endpoints; no Actual settlement or protected account replay; parent transport harness',objective_checks=checks,observer=report,receiver=result,reference=ref,folds=folds,blocked=blocked,actual_paths=0)
 print(json.dumps(result));(W/'h06r4e_matured_probe_receipt.json').write_text(json.dumps(result,indent=2))
finally:api(lib,'free_probe',[P],None)(h)
