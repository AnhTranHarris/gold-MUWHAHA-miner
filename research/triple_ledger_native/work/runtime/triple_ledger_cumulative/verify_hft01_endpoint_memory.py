"""Focused endpoint witness with explicit synthetic forecast inputs; not model performance."""
import argparse,json
from collections import Counter
from hft01_07_learner_connection import Cycle123Receiver,HFTReceiver,freeze
from hft01_endpoint_memory_connection import *
p=argparse.ArgumentParser();p.add_argument('--raw',required=True);a=p.parse_args();q=np.memmap(a.raw,dtype=freeze.Q,mode='r');c=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');h=HFTReceiver(c);r=HFT1EndpointReceiver(h);d=r.connect();stats=Counter();books={}
for key,lane in r.lanes.items():
    b,_=lane['teacher'];ps=sorted(lane['paths'],key=lambda v:(int(v['p']['meta']['fill']),tuple(v['p']['meta']['identity'])));z=native_one_batch([v['objective'] for v in ps]);ends=np.array([v['p']['end'] for v in ps],'i4');qt=q[:max(ends)];n=len(z['o']);scores=np.full(n,-.25,'f4');actions=np.ones(n,'i1')
    for i in range(len(ps)): scores[z['off'][i]:min(z['off'][i+1],z['off'][i]+3)]=.25
    pred={(fam,k):(scores,actions) for fam in ('slow','fast','ledger') for k in ('direct','matrix')};v=books.setdefault(b,Counter())
    for name in H1[b==2].MODES:
        out,diag=replay_bounded(qt,z,ends,pred,name,0.,b==2);known=out>=0;assert np.all(z['f'][known]+out[known]<ends[known]);stats['policy_calls']+=1;stats['requests']+=int(known.sum());v['requests']+=int(known.sum())
        if name=='matrix_memory':stats['memory_actual_reference_activations']+=int(diag[0]);stats['memory_corrective_reference_activations']+=int(diag[1]);stats['memory_reads']+=int(diag[2]+diag[3]);v.update(memory_activations=int(diag[0]+diag[1]),memory_reads=int(diag[2]+diag[3]))
        else:
            expected=[]
            for i,pp in enumerate(ps):
                sub=pp['objective'];sp={(fam,k):(scores[z['off'][i]:z['off'][i+1]],actions[z['off'][i]:z['off'][i+1]]) for fam,k in pred};rr,_=H1[b==2].replay(q[:ends[i]],sub,sp,name,0.);expected.extend(rr)
            assert np.array_equal(out,expected);stats['bounded_source_comparisons']+=len(expected)
    stats['origins']+=1
assert stats['origins']==54 and stats['memory_reads']>0
res=dict(connection=d,probe=dict(stats),probe_by_book={str(k):dict(v) for k,v in books.items()},forecast_inputs='explicit deterministic interface probe; not fitted model outputs',frozen_bank_recovered=False,fit_called=False,authority_changed=False)
(W/'hft01_endpoint_memory_receipt.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
