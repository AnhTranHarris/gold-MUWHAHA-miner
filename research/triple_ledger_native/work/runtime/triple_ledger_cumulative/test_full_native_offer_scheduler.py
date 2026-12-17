"""Original live nine-source coverage and paired execution transport regression.
The alternate BUY/no-entry actions below are fixtures, not fitted trading policy.
No fitting, reconstructed history or protected authority changes.
"""
from pathlib import Path
import os,inspect,json
os.environ.setdefault('TL_SOURCE_TEST_QUOTES','600')
# Reuse the source-exact setup from the preceding, protected regression.
exec(compile(Path(__file__).with_name('test_real_prefill_frontier.py').read_text().split('base,old_rows,old_p,old,old_seen,expected=')[0],'original_prefill_setup','exec'))
from inherited_dual_entry.lifecycle import full_offer_schedule
# The full protected population, not a selected-only replay schedule.
f,s,decision,_,_,_=full_offer_schedule(1,T.q,W.parent/'tl_run_results/inherited_dual_entry')
np.testing.assert_array_equal(f,T.f)
np.testing.assert_array_equal(s,T.s)
T.s0=np.ascontiguousarray(decision,'i1')
# Use the established regression's setup and readbacks, with an explicit
# opt-in authority value only for the isolated transport fixture.
body=inspect.getsource(T.run)
body=body.replace('JointEntryPort(lib,h,consumer,authority=authority)','JointEntryPort(lib,h,consumer,full_offer_research=authority)')
body=body.replace('extra=dict(route=route.receipt(lib,h),journal=j.tolist())','extra=dict(route=route.receipt(lib,h),journal=j.tolist(),coverage=joint.coverage() if hasattr(lib,"hg3_joint_entry_coverage") else None)')
exec(compile(body,'full_offer_replay_fixture','exec'),T.__dict__)
def run(binary,action=None,authority=False,expected_native=None):
 ns=callbacks();observer=CooperativeEntry(T.N);ports=[]
 def setup(lib,h):
  p=OperationalR99Port(lib,h,T.q,1,T.f,T.s);ns['v16'].r99_port=p;observer.attach(p);ports.append(p);ns['setup'](lib,h)
 def consume(port,h,k,d,t,state,parent,dual):
  assert ports[0].prefill_publication(d,t) is not None
  assert all(r['ready']<d for r in ports[0].latest_records)
  observer(port,h,k,d,t,state,parent,dual)
  return dual if action is None else action(k,dual)
 control,_,extra=T.run(binary,0,True,False,RouteHandoff(T.f0,T.q),consume,authority=authority,setup=setup)
 assert not ns['errors'],ns['errors']
 assert ports[0].calls==len(ns['v16'].rows)==(T.N if expected_native is None else expected_native)
 return control,extra
base,_=run('engine_aovl_triple_prefill_native.so')
new,receipt=run('engine_aovl_triple_full_offer_native.so')
for a,b in zip(base,new):np.testing.assert_array_equal(a,b)
assert receipt['coverage']['complete'] and receipt['coverage']['matched']==T.N
# Create one no-entry input solely for an admission transport fixture. The
# original quote, union and all specialist/math and account mechanisms remain.
T.s0=T.s0.copy();T.s0[0]=-1
candidate,trial=run('engine_aovl_triple_full_offer_native.so',lambda k,dual:0 if k==0 else -1 if k==1 else 1-dual if k==2 else dual,True)
j=np.asarray(trial['journal']);assert j[0,5]==-1 and j[0,6]==j[0,7]==0
assert j[1,5]>=0 and j[1,6]==j[1,7]==-1
assert candidate[1][0,0]==1 and candidate[1][1,0]==6
assert np.all(candidate[1][2:4,0]==6)
assert j[2,5]>=0 and j[2,6]==j[2,7]==1-j[2,5]
assert candidate[1][4+j[2,7],0]==1 and candidate[1][4+j[2,5],0]==6
assert trial['coverage']['complete']
r=dict(quotes=T.n,original_full_offer_count=T.N,native_coverage=receipt['coverage'],protected_execution_and_ledgers_exact=True,fixture_admission_executed=True,fixture_no_entry_executed=True,fixture_direction_change_executed=True,research_execution_coverage=trial['coverage'],fit_called=False,policy_qualified=False,authority_promoted=False)
print(json.dumps(r,indent=2),flush=True);(W/'full_native_offer_scheduler_receipt.json').write_text(json.dumps(r,indent=2)+'\n')

if os.environ.get('TL_TEST_GAP')!='1':raise SystemExit(0)
# An intentionally incomplete paired schedule must report the missing native
# opportunity. In isolated execution research it must invalidate the replay.
T.q=T.q[:150];T.n=len(T.q);keep=np.flatnonzero((T.f0<150)&(T.f0!=135))
for name in ('f0','s0','scores','profit','loss','state','group','legacy','valid','fit','available'):
 setattr(T,name,np.ascontiguousarray(getattr(T,name)[keep]))
T.N=len(T.f0);T.f=np.repeat(T.f0,2);T.s=np.tile(np.array([0,1],'i1'),T.N);T.off=np.zeros(len(T.f)+1,'i4')
_,g=run('engine_aovl_triple_full_offer_native.so',expected_native=3)
assert g['coverage']['gaps']==[[135,2]] and not g['coverage']['complete']
try:run('engine_aovl_triple_full_offer_native.so',lambda k,dual:dual,True,expected_native=3)
except AssertionError:pass
else:raise AssertionError('incomplete native schedule accepted in execution research')
r['missing_native_offer_detected']=True;r['incomplete_execution_research_rejected']=True;r['negative_fixture_gap']=g['coverage']
(W/'full_native_offer_scheduler_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2),flush=True)
