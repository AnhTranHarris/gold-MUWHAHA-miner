from ddei07_08_morphology_connection import *
import tempfile
raw=W.parent/'tl_range05_scratch/raw/month02.bin';assert sha(raw)==DEP['raw'][raw.name]
q=np.memmap(raw,freeze.Q,'r');front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');parent=DDEI06Receiver(front);parent.connect();receiver=DDEI0708Receiver(parent);out=receiver.connect()
assert out['origins']==54 and out['recipient_lanes']==30
bindings=0;known=0
for key,lane in receiver.lanes.items():
    a=lane['direct'];ref=lane['reference'];t=lane['teacher'];bindings+=len(receiver.interfaces(key));assert all(callable(x) for x in receiver.interfaces(key).values());assert len(lane['policies'])==15
    assert np.all(np.isfinite(a['morph'])) and np.all(np.isfinite(t['morph']))
    assert np.array_equal(a['known'],parent.lanes[key]['direct']['known'])
    assert not np.any(a['known']&~a['matched'][a['i']]);assert np.all(lane['ddei08_reference'][~a['matched']]==-1)
    for rr in lane['policies'].values():assert np.all(rr[~a['matched']]==-1)
    ix=np.flatnonzero(t['known']);y=D7.targs(t,ix);assert y.shape==(len(ix),12);known+=len(ix)
    # Original archived prototype and ridge predict, no fit. Prefix witness for one event per lane.
    if len(ref['x']):
        k=len(ref['x'])//2;i=ref['i'][k];f=ref['f'][i];o=ref['o'][k];z={'x':ref['x'][k:k+1],'i':np.array([0]),'o':ref['o'][k:k+1],'f':ref['f'][i:i+1],'s':ref['s'][i:i+1]}
        np.testing.assert_array_equal(D7.add(q[:f+o+1],z)['morph'][0],ref['morph'][k])
    try:receiver.policy_lane(key,dict(lane=key,domain='historical_reference',fit_through_ms=0));raise AssertionError('reference accepted')
    except ValueError:pass
    assert receiver.grade_lane(key,a['r'],0)['delta']==0
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/'native.npz';out.update(receiver.publish(p));key=next(iter(receiver.lanes));a=load_history7(p,key)
    for kind in ('direct','teacher','reference'):
        for name,v in a[kind].items():np.testing.assert_array_equal(v,receiver.lanes[key][kind][name])
out.update(deferred_callable_interfaces=bindings,unique_native_paths=len(parent.packets),original_source_members=len(PINS7),morphology_prefix_check=True,history_roundtrip=True,reference_bank_rejection=True,source_quote_sha256=DEP['raw'][raw.name],month=front.month,quote_frontier=front.cutoff,ordinary_cumulative_replayed=False)
assert known==out['teacher_known'] and known>0
(W/'ddei07_08_connection_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
