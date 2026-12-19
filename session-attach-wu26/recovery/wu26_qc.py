"""Engineering-only tests using explicitly supplied received replay artifacts."""
import argparse,json,sys,tempfile
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from warm_lifecycle.guard_trace_spool import GuardTraceSpool,ROW
from warm_lifecycle.recovery_boundary import reconcile,digest
from received_strict_comparator import ReceivedStrictComparator

Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
def getq(p):return np.memmap(p,Q,'r')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--april-tape',required=True,type=Path);ap.add_argument('--april-run',required=True,type=Path);ap.add_argument('--april-control',required=True,type=Path);ap.add_argument('--may-tape',required=True,type=Path);ap.add_argument('--may-run',required=True,type=Path);a=ap.parse_args()
    q=getq(a.april_tape);c=ReceivedStrictComparator(q,4)
    with np.load(a.april_run/'native_outputs.npz') as z,np.load(a.april_control/'native_outputs.npz') as old:
        assert z.files==old.files
        assert all(np.array_equal(z[k],old[k],equal_nan=True) for k in z.files)
        m=z['hft_meta'];m=m[(m[:,0]==6)&(m[:,6]>=50)&(m[:,6]<500)&(m[:,7]<26500)]
        assert len(m)==1
        _,id,f,s,j,*_=map(int,m[0]);end=int(z['orders'][id,1])
    assert (a.april_run/'trades.csv').read_bytes()==(a.april_control/'trades.csv').read_bytes()
    guard=c.evaluate(f,s,j);settlement=c.evaluate(f,s,end);mature=c.evaluate(f,s,len(q)-1)
    assert guard[0] is None and settlement[0] is None and mature[0]==-26501 and mature[1]>end
    # Adversarial mutation outside the received settlement frontier. No live quote
    # result may change; this is a software causality test, not market evidence.
    q2=q.copy();q2['a'][end+1:]+=1234;q2['b'][end+1:]+=1234;q2.setflags(write=False)
    assert ReceivedStrictComparator(q2,4).evaluate(f,s,end)==settlement
    snap=json.loads((a.april_run/'progress.json').read_text())['recovery_boundary'];assert len(snap['positions'])==1
    p=snap['positions'][0];identity=dict(broker_server='ENGINEERING_FIXTURE',account_id='SIMULATION',symbol='XAUUSD')
    broker={k:p[k] for k in ('side','units_001_lot','entry_ms','entry_price_cents')};broker['ticket']='TEST_ONLY';ticket=dict(broker,identity=identity)
    obs=dict(identity=identity,utc_ms=snap['meta']['utc_ms'],complete_position_and_order_snapshot=True,balance_cents=snap['account']['balance_cents'],positions=[broker],pending_orders=[])
    ack={str(p['engine_id']):ticket}
    good=reconcile(snap,identity,obs,ack);assert good['position_reconciliation_passed'] and not good['execution_authorized']
    from copy import deepcopy
    negatives={}
    for name,change in [('missing_ticket',lambda x:x.update(positions=[])),('wrong_side',lambda x:x['positions'][0].update(side=1-p['side'])),('wrong_volume',lambda x:x['positions'][0].update(units_001_lot=2)),('stale',lambda x:x.update(utc_ms=0)),('wrong_account',lambda x:x.update(identity={})),('pending_order',lambda x:x.update(pending_orders=[{'ticket':'UNMATCHED'}])),('balance_drift',lambda x:x.update(balance_cents=x['balance_cents']+1))]:
        bad=deepcopy(obs);change(bad);out=reconcile(snap,identity,bad,ack);assert not out['position_reconciliation_passed'];negatives[name]=out['issues']
    bad=deepcopy(snap);bad['positions'][0]['phase']+=1
    assert not reconcile(bad,identity,obs,ack)['position_reconciliation_passed']
    assert not reconcile(snap,identity,obs,{})['position_reconciliation_passed']
    # Genuine May R99 causal projections were spooled while the 4X gate was active.
    # Exercise both independent directions and full original contract-selection
    # code on their own physically received 30-second horizons.
    qm=getq(a.may_tape);file=a.may_run/'hft08_guard_trace.bin'
    sp=GuardTraceSpool.__new__(GuardTraceSpool);sp.path=file;sp.f=file.open('rb');sp.count=file.stat().st_size//ROW.size
    raw=file.read_bytes();cm=ReceivedStrictComparator(qm,5,SimpleNamespace(guard_spool=sp));sides=Counter();outcomes=Counter();changes=0
    for offset in range(0,len(raw),ROW.size):
        row=ROW.unpack_from(raw,offset);f,s=row[:2]
        assert sp.read(f,s,f) is None and sp.read(f,1-s,f+1) is None
        assert np.array_equal(sp.read(f,s,f+1),np.asarray(row[2:],'f4')[None,:])
        if f+1>=len(qm):continue
        r,ready,proof=cm.evaluate(f,s,len(qm)-1)
        stages=proof['stages'];sides[s]+=1;outcomes[proof['reason']]+=1
        changes+=int(len(stages)==5 and stages[3]!=stages[4])
    sp.f.close()
    print(json.dumps(dict(april_native_arrays_exact=17,april_trades_exact=True,guard=guard,settlement=settlement,matured=mature,future_mutation_invariant=True,reconciliation_fixture_passed=True,reconciliation_negative_cases=negatives,tampered_checkpoint_rejected=True,unconfirmed_ticket_rejected=True,may_trace_rows=sp.count,may_tested_sides=dict(sides),may_comparator_outcomes=dict(outcomes),may_4x_request_changes=changes,may_comparator_stats=dict(cm.stats)),indent=2))
if __name__=='__main__':main()
