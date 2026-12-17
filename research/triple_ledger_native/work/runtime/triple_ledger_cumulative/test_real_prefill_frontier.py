"""Native original-proposal ordering regression. No synthetic forecast or fit."""
from pathlib import Path
import os,sys,json,hashlib
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import numpy as np
import test_joint_entry_native as T
from inherited_dual_entry.route_handoff import RouteHandoff
from inherited_dual_entry.cooperative_entry import CooperativeEntry,UNAVAILABLE
from inherited_dual_entry.triple_handoff import bind
from r99_operational_port import OperationalR99Port,OperationalR99V16
from r99_book_connection import ORIGINS
W=T.W
os.environ.update(AOVL_V2_SOURCE=str(W/'original_v2'),V16_NATIVE_UNION='1')
for i in range(9,22):os.environ['ENABLE_V'+str(i)]='1'
os.environ['ENABLE_V11_EVENT']='1';sys.argv=[str(W/'run_native.py'),'v8']
source=(W/'run_native.py').read_text()
# Use the existing original callback setup unchanged except for the same
# OperationalR99V16 instance used by the ordinary inherited driver.
def callbacks():
 ns={'__file__':str(W/'run_native.py'),'__name__':'original_callbacks'}
 exec(compile(source[:source.index("lib=C.CDLL(str(W/'engine_aovl.so'))")],str(W/'run_native.py'),'exec'),ns)
 ns['v16']=OperationalR99V16()
 a=source.index(" assert B('hg_aovl_bind'");b=source.index(' # Each decision is issued',a)
 block='def setup(lib,h):\n B=lambda name,args,ret=I:bind(lib,name,args,ret)\n'+source[a:b]
 ns['bind']=bind;exec(block,ns)
 return ns
limit=int(os.environ.get('TL_SOURCE_TEST_QUOTES','3000'));T.q=T.q[:limit];T.n=len(T.q)
keep=T.f0<T.n-1
for name in ('f0','s0','scores','profit','loss','state','group','legacy','valid','fit','available'):
 setattr(T,name,np.ascontiguousarray(getattr(T,name)[keep]))
T.N=len(T.f0);T.f=np.repeat(T.f0,2);T.s=np.tile(np.array([0,1],'i1'),T.N);T.off=np.zeros(len(T.f)+1,'i4')
assert T.N>0
route=RouteHandoff(T.f0,T.q)
def replay(binary):
 ns=callbacks();C=CooperativeEntry(T.N);seen=[];ports=[]
 def setup(lib,h):
  p=OperationalR99Port(lib,h,T.q,1,T.f,T.s);ns['v16'].r99_port=p;C.attach(p);ports.append(p)
  ns['setup'](lib,h)
 def consume(port,h,k,d,t,state,parent,dual):
  p=ports[0];current=p.prefill_publication(d,t)
  if current is not None:
   row=p.source.rows[-1];assert row['d']==d and row['dt']==t and row['t']==T.q['t'][d+1]
   assert all(rec['ready']<d for rec in p.latest_records)
   assert all(x.decision==d and x.timestamp_ms==t and x.ordinal==len(p.source.rows)-1 for x in p.last[1].values())
   assert len(p.last[1]) in (0,len(ORIGINS),2*len(ORIGINS))
   seen.append(d)
  return C(port,h,k,d,t,state,parent,dual)
 control,_,extra=T.run(binary,0,True,False,route,consume,setup=setup)
 assert not ns['errors'],ns['errors'];p=ports[0];rows=ns['v16'].rows
 assert len(rows)==len(set(r['d'] for r in rows))==p.calls
 eligible=sorted(set(int(x)-1 for x in T.f0)&set(r['d'] for r in rows))
 return control,rows,p,C,seen,eligible
base,old_rows,old_p,old,old_seen,expected=replay('engine_aovl_triple_joint_native.so')
new,new_rows,new_p,C,seen,eligible=replay('engine_aovl_triple_prefill_native.so')
assert expected==eligible and eligible, (expected,eligible)
assert seen==eligible,(len(seen),len(eligible))
assert len(old_seen)<len(seen),(old_seen,seen)
for a,b in zip(base,new):np.testing.assert_array_equal(a,b)
assert len(old_rows)==len(new_rows)
for a,b in zip(old_rows,new_rows):
 assert (a['d'],a['dt'],a['t'])==(b['d'],b['dt'],b['t'])
 for k in ('raw_mask','mask','p','x','original_policy_out','branch','pre','y'):np.testing.assert_array_equal(a[k],b[k])
 assert a['mature']==b['mature']
assert old_p._snapshot_records==new_p._snapshot_records
assert np.all(C.decisions==UNAVAILABLE) # no fitted triple policy invented
r=dict(quotes=T.n,scheduled_offers=T.N,original_native_union_offers=len(new_rows),intersection=len(eligible),old_current_prefill=len(old_seen),repaired_current_prefill=len(seen),source_publications_exact=True,protected_execution_and_all_ledgers_exact=True,matured_native_records_equal=True,strict_prior_maturity=True,original_router_reference_checks=new_p.reference_checks,original_recipient_queries=new_p._query_count,fit_called=False,synthetic_forecasts=False,joint_authority_promoted=False)
print(json.dumps(r,indent=2),flush=True);(W/'real_prefill_frontier_receipt.json').write_text(json.dumps(r,indent=2)+'\n')
