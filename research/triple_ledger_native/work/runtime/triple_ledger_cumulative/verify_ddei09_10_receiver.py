from ddei09_10_reserve_connection import *
import tempfile
raw=W.parent/'tl_range05_scratch/raw/month02.bin';assert sha(raw)==DEP['raw'][raw.name]
q=np.memmap(raw,freeze.Q,'r');front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');p=DDEI06Receiver(front);p.connect();parent=DDEI0708Receiver(p);parent.connect();receiver=DDEI0910Receiver(parent);out=receiver.connect()
assert out['origins']==54 and out['recipient_lanes']==30
bindings=0;known=0;atlas_checks=0
for key,lane in receiver.lanes.items():
    a=lane['direct'];t=lane['teacher'];r=lane['reference'];b=lane['teacher_role'][0]
    bindings+=len(receiver.interfaces(key));assert all(callable(x) for x in receiver.interfaces(key).values());assert len(lane['policies'])==15
    for z in (a,t,r):assert np.all(np.isfinite(z['shape'])) and np.all(np.isfinite(z['res']))
    if b==0:assert not t['resknown'].any() and not lane['atlas']['teacher'][1].any()
    if b==2:
        ix=t['resknown'];np.testing.assert_array_equal(t['res'][ix,:3],t['signed_res'][ix,3:6]);np.testing.assert_array_equal(t['res'][ix,3:6],t['signed_res'][ix,:3])
    ix=np.flatnonzero(t['known']);assert D9.targets(t,ix).shape==(len(ix),24);known+=len(ix)
    for rr in lane['policies'].values():assert np.all(rr[~r['matched']]==-1)
    assert receiver.grade_lane(key,a['r'],0)['delta']==0
    if len(t['x']):
        k=len(t['x'])//2;i=t['i'][k];f=t['f'][i];o=t['o'][k];z={'f':t['f'][i:i+1],'s':t['s'][i:i+1],'i':np.array([0]),'o':t['o'][k:k+1]}
        np.testing.assert_array_equal(D9.augment(q[:f+o+1],z)['shape'][0],t['shape'][k])
    ii=np.flatnonzero(lane['atlas']['teacher'][1]);
    if len(ii):
        i=ii[0];e=t['end'][i];sl=slice(i,i+1);expected,c=D10.pycheck(q[:e],p.g[:e],t['f'][sl],t['s'][sl],t['r'][sl]);np.testing.assert_array_equal(expected,lane['atlas']['teacher'][0][i]);assert c==1;atlas_checks+=expected.size+1
    try:receiver.policy_lane(key,dict(lane=key,domain='historical_reference',fit_through_ms=0));raise AssertionError('reference accepted')
    except ValueError:pass
with tempfile.TemporaryDirectory() as td:
    path=Path(td)/'native.npz';out.update(receiver.publish(path));key=next(iter(receiver.lanes));h=load_history9(path,key)
    for kind in ('direct','teacher','reference'):
        for name,v in h[kind].items():np.testing.assert_array_equal(v,receiver.lanes[key][kind][name])
        for v,w in zip(h['atlas'][kind],receiver.lanes[key]['atlas'][kind]):np.testing.assert_array_equal(v,w)
out.update(deferred_callable_interfaces=bindings,unique_native_paths=len(p.packets),original_source_members=len(PINS9),atlas_checks=atlas_checks,history_roundtrip=True,source_quote_sha256=DEP['raw'][raw.name],month=front.month,quote_frontier=front.cutoff,ordinary_cumulative_replayed=False)
assert known==out['teacher_known'] and out['teacher_reserve']>0 and out['teacher_atlas_observations']>0
(W/'ddei09_10_connection_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
