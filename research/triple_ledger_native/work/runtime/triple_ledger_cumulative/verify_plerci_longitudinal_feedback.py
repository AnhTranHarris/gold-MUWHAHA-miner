import json,hashlib
from plerci_longitudinal_feedback import *
from h06r_cycles123_connection import Cycle123Receiver
from verify_plerci_native_veto import NativeMaturityBranches
q=qload(2)[:30000];front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');h=BookFeedback(front);a=h.connect();assert a['recipient_origins']==54 and a['recipient_lanes']==30
for s in h.streams.values():
 for m in s.t:assert (s.teacher(int(m))['ready_ms']<m).all()
q2=qload(2)[:35116]
with np.load(W/'plerci_chain_native_actual_fixture.npz') as z:
 assert hashlib.sha256(memoryview(q2)).hexdigest()==str(z['quote_hash']);chain=ActualChain(q2,z['f'],z['out'],2,complete_journal=True);assert chain.cash.sum()==round(z['st'][0]-50000);a['separate_actual_account']=dict(settlements=len(chain.cash),cash_cents=int(chain.cash.sum()),day_complete=False)
print('BOOK',json.dumps(a),flush=True)
m=5;q=qload(m)[:35116];cut=int(q['t'][0]);r=NativeBranchSupport.saved(m,cut);assert len(r.support)==197 and r.support.maturity.max()<cut
z=dict(np.load(W/f'plerci_veto_hft_m{m}_35116.npz'));e=dict(np.load(W/f'plerci_veto_protection_m{m}_35116.npz'));native=NativeMaturityBranches(m,q,z,e);counts=Counter();decisions=Counter();events=known=0
for lo in np.r_[0,np.flatnonzero(np.diff(native.times//1800000))+1][:2]:
 lo=int(lo);hi=int(np.searchsorted(native.times,native.times[lo]+300000,'left'))
 if native.times[lo]+332000>=q['t'][-1]:continue
 for lat in (0,-2):
  o,stats,ev,ix,end=native.run(lo,hi,lat,100.)
  for mm,x in ev:
   ans=r.query(x,2 if x[41] else 1,int(mm[10]));events+=1;counts.update(ans['forecast'].keys());decisions.update(k for k,v in ans['decisions'].items() if v);known+=bool(ans['forecast'])
assert events and known
b=dict(prior_rows=len(r.support),prior_max_maturity=int(r.support.maturity.max()),cutoff=cut,original_index_partitions=len(r.models),conditional_partitions=len(r.conditional.models),native_events=events,events_with_reference=known,events_without_reference=events-known,forecast_counts=dict(counts),reference_gate_selections=dict(decisions),scope='earlier April isolated native branches, May native event queries; no independent book account teachers',fit_called=False,authority_changed=False)
rec=dict(book_feedback=a,native_branch_reference=b);(W/'plerci_longitudinal_feedback_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print('BRANCH',json.dumps(b),flush=True)
