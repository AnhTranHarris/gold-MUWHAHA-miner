"""Focused native DDEI06 source connection witness, no model fitting."""
from ddei06_event_transition_connection import *
import tempfile
raw=W.parent/'tl_range05_scratch/raw/month02.bin';assert sha(raw)==DEP['raw'][raw.name]
q=np.memmap(raw,freeze.Q,'r');front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');receiver=DDEI06Receiver(front);out=receiver.connect();n=0;bindings=0
assert out['origins']==54 and out['recipient_lanes']==30
for key,a in receiver.lanes.items():
    bindings+=len(receiver.interfaces(key));assert all(callable(v) for v in receiver.interfaces(key).values());assert len(a['policies'])==32
    for r in a['policies'].values():assert np.all(r[~a['direct']['matched']]==-1)
    assert not np.any(a['direct']['known']&~a['direct']['matched'][a['direct']['i']])
    try:receiver.policy_lane(key,dict(lane=key,domain='historical_reference',fit_through_ms=0));raise AssertionError('reference bank accepted')
    except ValueError:pass
    # The native receiver uses original per-path grade bounds, not the full tape.
    score=receiver.grade_lane(key,a['direct']['r'],0);assert score['delta']==0 and score['lost']==0 and score['changes']==0
for p in receiver.packets.values():
    a=p['source_signed'];b=p['source_objective'];m=p['record'];np.testing.assert_array_equal(a['x'],b['x']);np.testing.assert_array_equal(a['known'],b['known']);np.testing.assert_array_equal(a['delta']*(-1 if m['book']==2 else 1),b['delta']);n+=int(a['known'].sum())
    if not p['source_matched']:assert p['source_ref']==-1 and not a['known'].any()
    if m['book']==0:assert p['teacher_domain']=='actual_observed_request'
with tempfile.TemporaryDirectory() as t:
    path=Path(t)/'native.npz';out.update(receiver.publish(path));key=next(iter(receiver.lanes));a=load_history(path,key)
    for kind in ('direct','teacher','reference'):
        for name,val in a[kind].items():np.testing.assert_array_equal(val,receiver.lanes[key][kind][name])
assert out['native_teacher_known']>0 and out['direct_known']>0
out.update(deferred_callable_interfaces=bindings,unique_native_paths=len(receiver.packets),unique_known_direct_events=n,original_source_members=len(PINS),history_roundtrip=True,original_reference_bank_rejection=True,source_quote_sha256=DEP['raw'][raw.name],month=front.month,quote_frontier=front.cutoff,ordinary_cumulative_replayed=False)
(W/'ddei06_event_transition_connection_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
