from ddei_family_connection import *
import tempfile
raw=W.parent/'tl_range05_scratch/raw/month02.bin';assert sha(raw)==DEP['raw'][raw.name]
q=np.memmap(raw,freeze.Q,'r');front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');p=DDEI06Receiver(front);p.connect();late=DDEI111213Receiver(p);late.connect();r=DDEIFamilyReceiver(p,late);out=r.connect();assert out['origins']==54 and out['recipient_lanes']==30
checks=Counter();paths=set()
for key,lane in r.lanes.items():
    b,s=lane['teacher_role'];checks['callable_interfaces']+=len(r.interfaces(key));assert all(callable(v) for v in r.interfaces(key).values())
    for kind in ('direct','teacher','reference'):
        a=lane['early'][kind];z=lane['geometry'][kind];j=lane['joint'][kind];f=lane['fast'][kind];assert np.all(a['s']==s);assert np.all((a['o']<0)|((a['f'][:,None]+a['o'])<a['end'][:,None]));assert a['x'].shape[-1]==22;assert z['orig'].shape[-1]==360;assert z['quant'].shape[-1]==72;assert z['fb'].shape[-1]==48;assert np.isfinite(z['orig']).all();assert np.isfinite(z['quant']).all();assert np.all(z['f']<z['end']);assert np.all(a['trace12'][~a['trace_matched']]==0)
        np.testing.assert_array_equal(j['x'][:,J.AGES],f['x'][:,J.AGES]);np.testing.assert_array_equal(j['o'][:,J.AGES],f['o'][:,J.AGES]);np.testing.assert_array_equal(j['rel'],f['rel']);checks['fast_original_parity']+=j['x'][:,J.AGES].size+j['o'][:,J.AGES].size+j['rel'].size
        if b==0:assert np.all(a['p'][:,0]==0) and np.all(a['y'][...,0]==NA)
        if b==2 and kind!='reference':
            np.testing.assert_array_equal(a['v'],-a['signed_v']);np.testing.assert_array_equal(a['base'],-a['signed_base']);
            m=a['signed_y'][...,0]!=NA;np.testing.assert_array_equal(a['y'][...,0][m],-a['signed_y'][...,1][m]);np.testing.assert_array_equal(a['y'][...,1][m],-a['signed_y'][...,0][m])
        for row in lane['audit01'][kind]:assert row['common']<=row['entries']
        paths.update(tuple(x) for x in a['identity'])
    for nm in ('reference2','reference4','reference5','reference14','reference15'):
        for v in lane[nm].values():assert np.all(v[~lane['early']['reference']['matched']]==-1)
    for v in lane['forecast14'].values():np.testing.assert_allclose(v.sum(-1),1,atol=1e-10)
    for stage in (2,4,14):
        try:r.fit_arguments(key,{'meta':{'complete_history':False,'month':1},'lane':{'key':repr(key)}},stage);raise AssertionError('Diagnostic history accepted')
        except ValueError:pass
    assert len(lane['reference2'])==12 and len(lane['reference4'])==48 and len(lane['reference5'])==10 and len(lane['reference14'])==24 and len(lane['reference15'])==3
with tempfile.TemporaryDirectory() as td:
    path=Path(td)/'family.npz';out.update(r.publish(path));key=next(iter(r.lanes));h=load_family_history(path,key)
    for fam in ('early','geometry','joint','fast'):
        for kind in ('direct','teacher','reference'):
            for k,v in r.lanes[key][fam][kind].items():np.testing.assert_array_equal(v,h[fam][kind][k]);checks['history_roundtrip_arrays']+=1
assert all(sha(p)==h for p,h in PINS_FAMILY.items())
out.update(dict(checks),original_source_members=len(PINS_FAMILY),unique_native_paths=len(paths),source_quote_sha256=DEP['raw'][raw.name],month=front.month,quote_frontier=front.cutoff,ordinary_cumulative_replayed=False,independent_prior_bank_available=False)
(W/'ddei_family_connection_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2),flush=True)
