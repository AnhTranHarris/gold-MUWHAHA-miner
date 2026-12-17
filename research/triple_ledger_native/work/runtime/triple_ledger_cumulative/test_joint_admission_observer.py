"""Test-only candidate transport. No economic forecast, training or live order change."""
import json
import numpy as np
import test_joint_entry_native as T
from inherited_dual_entry.route_handoff import RouteHandoff
T.q=T.q[:600];T.n=len(T.q);keep=T.f0<T.n-1
for name in ('f0','s0','scores','profit','loss','state','group','legacy','valid','fit','available'):
 setattr(T,name,np.ascontiguousarray(getattr(T,name)[keep]))
T.N=len(T.f0);T.f=np.repeat(T.f0,2);T.s=np.tile(np.array([0,1],'i1'),T.N);T.off=np.zeros(len(T.f)+1,'i4');T.s0[::3]=-1
route=RouteHandoff(T.f0,T.q)
base,_,_=T.run('engine_aovl_triple_prefill_native.so',0,True,False,route)
cand,_,extra=T.run('engine_aovl_triple_prefill_native.so',0,True,False,route,lambda p,h,k,d,t,st,parent,dual:0 if dual<0 else -1)
for a,b in zip(base,cand):np.testing.assert_array_equal(a,b)
j=np.asarray(extra['journal']);assert np.all(j[:,5]==j[:,7]);assert np.all((j[:,5]<0)!=(j[:,6]<0))
r=dict(quotes=T.n,offers=T.N,research_admission_changes_recorded=len(j),research_new_entries=int(((j[:,5]<0)&(j[:,6]>=0)).sum()),research_no_entry=int(((j[:,5]>=0)&(j[:,6]<0)).sum()),protected_execution_equal=True,test_only_transport=True,fit_called=False,authority_changed=False)
assert r['research_new_entries']>0 and r['research_no_entry']>0
(T.W/'joint_admission_observer_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
