from ddei11_13_competing_connection import *
import tempfile
raw=W.parent/'tl_range05_scratch/raw/month02.bin';assert sha(raw)==DEP['raw'][raw.name]
q=np.memmap(raw,freeze.Q,'r');front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');p=DDEI06Receiver(front);p.connect();receiver=DDEI111213Receiver(p);out=receiver.connect()
assert out['origins']==54 and out['recipient_lanes']==30
bindings=0;checks=0;class_count=Counter();native_paths=set()
for key,lane in receiver.lanes.items():
    a,t,r=(lane[k] for k in ('direct','teacher','reference'));b,s=lane['teacher_role'];bindings+=len(receiver.interfaces(key));assert all(callable(v) for v in receiver.interfaces(key).values());assert len(lane['policies'])==28
    for z in (a,t,r):
        assert np.all(z['s']==s);assert np.all((z['o']<0)|((z['f'][:,None]+z['o'])<z['end'][:,None]));assert np.all(np.isfinite(z['x']));assert np.all(np.isfinite(z['trace']));assert np.all(z['f']<z['end']);assert np.all(z['ready_ms']>=q['t'][z['end']-1]);assert D11.targets(z['y']).shape[-1]==18
        assert np.all(z['trace'][~r['matched']]==0)
    if b==0:assert np.all(lane['atlas']['teacher'][1][...,1]==0)
    if b==2:
        np.testing.assert_array_equal(t['v'],-t['signed_v']);np.testing.assert_array_equal(t['y'][...,:2],t['signed_y'][...,[1,0]]);np.testing.assert_array_equal(t['y'][...,2:10],-t['signed_y'][...,2:10])
    for v in lane['policies'].values():assert np.all(v[~r['matched']]==-1)
    for v in lane['forecasts'].values():assert np.all(np.isfinite(v));assert np.all(v>=0);np.testing.assert_allclose(v.sum(1),1,atol=1e-10)
    rr=lane['rows']['teacher'];assert len(rr['y'])==0 or ((rr['y']>=0)&(rr['y']<=2)).all();class_count.update(rr['y'].tolist());native_paths.update(tuple(x) for x in t['identity'])
    # Compare one covered original atlas path per route with its Python source checker.
    ii=np.flatnonzero((t['end']>t['f']+2)&(b!=0))
    if len(ii):
        i=ii[0];sl=slice(i,i+1);z={k:v[sl] for k,v in t.items()};end=int(z['end'][0]);tr=z['trace'];prov=np.zeros(1,'i1');prov[tr[:,1]>0]=1;j=(tr[:,0]>0)&(tr[:,1]==0);prov[j]=2+np.argmax(tr[j,13:17],axis=1)
        x,e=D12.check(q[:end],p.g[:end],z['f'],z['s'],z['r'],prov);y,f=D12.calc(q[:end],z['f'],z['s'],z['r'],prov);np.testing.assert_array_equal(x,y);np.testing.assert_array_equal(e,f);checks+=x.size+e.size
    try:receiver.policy_lane(key,dict(lane=key,domain='historical_reference',fit_through_ms=0));raise AssertionError('Historical reference incorrectly accepted')
    except ValueError:pass
with tempfile.TemporaryDirectory() as td:
    path=Path(td)/'history.npz';out.update(receiver.publish(path));key=next(iter(receiver.lanes));h=load_history11(path,key)
    for kind in ('direct','teacher','reference'):
        for name,v in h[kind].items():np.testing.assert_array_equal(v,receiver.lanes[key][kind][name])
        for x,y in zip(h['atlas'][kind],receiver.lanes[key]['atlas'][kind]):np.testing.assert_array_equal(x,y)
assert all(sha(ROOT11/n)==h for n,h in PINS11.items())
out.update(deferred_callable_interfaces=bindings,unique_native_paths=len(native_paths),original_source_members=len(PINS11),atlas_checks=checks,history_roundtrip=True,race_teacher_class_counts=dict(class_count),source_quote_sha256=DEP['raw'][raw.name],month=front.month,quote_frontier=front.cutoff,ordinary_cumulative_replayed=False,independent_prior_bank_available=False,reference_unmatched=out['paths']-out['reference_trace_known'])
(W/'ddei11_13_connection_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
