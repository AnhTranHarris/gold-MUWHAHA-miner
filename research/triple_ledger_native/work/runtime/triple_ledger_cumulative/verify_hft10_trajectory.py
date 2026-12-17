"""Focused source-native HFT10 connection, no fitting."""
from hft10_trajectory_connection import *
import tempfile
raw=W.parent/'tl_range05_scratch/raw/month02.bin';pins={Path(n).name:h for h,n in (line.split() for line in (W/'original_hft/HybridGate_ENTRY_FREEZE_V21_20261128/audit/RAW_QUOTES.sha256').read_text().splitlines())};assert sha(raw)==pins[raw.name]
q=np.memmap(raw,dtype=freeze.Q,mode='r');c=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');h=HFTReceiver(c);eight=HFT8Receiver(h);parent=HFT8ParentMemoryReceiver(eight);r=HFT9Receiver(parent);x=HFT10Receiver(r);d=x.connect();checks=0;bindings=0
for k,a in x.lanes.items():
    funcs=x.interfaces(k);bindings+=sum(callable(v) for v in funcs.values());assert all(callable(v) for n,v in funcs.items() )
    assert a['packed']['X'].shape[1]==113;assert not len(a['ready']) or a['ready'].max()<x.cutoff
    try:x.prepare_cost(k,dict(lane=k,domain='historical_reference',month=1,fit_through_ms=0));raise AssertionError('frozen bank accepted')
    except ValueError:pass
for p in x.packets.values():
    z=p['signed'];o=p['z'];end=p['p']['end'];b=p['p']['book'];j=J10[b==2];v=p['packed'];assert np.array_equal(v['ak'],o['ak'].all(2));np.testing.assert_allclose(v['d'],(o['av']/100.-o['av'][:,0:1]/100.).min(2),atol=1e-6)
    for i,k in enumerate(o['j']):
        sub={key:val[i:i+1] for key,val in o.items()};np.testing.assert_allclose(j.geom(x.q[:int(k)+1],sub)[0],v['X'][i],rtol=1e-6,atol=1e-7);checks+=113
    assert np.all(o['j']<end)
with tempfile.TemporaryDirectory() as t:
    p=Path(t)/'h.npz';d.update(x.publish(p));key=next(iter(x.lanes));a=load_history(p,key)
    restored=HFT10Receiver.reopen(p,q,sha(p));assert not restored.complete and len(restored.lanes)==len(x.lanes)
    for kind in ('packed','z','teacher'):
        for field,val in a[kind].items():np.testing.assert_array_equal(val,x.lanes[key][kind][field])
assert d['origins']==54 and d['recipient_lanes']==30
assert d['known_action_pairs']>0
out=dict(d,unique_native_paths=len(x.packets),deferred_callable_interfaces=bindings,prefix_geometry_checks=checks,source_quote_sha256=pins[raw.name],month=x.month,quote_frontier=c.cutoff,history_roundtrip=True,reference_bank_rejection=True,ordinary_cumulative_replayed=False)
(W/'hft10_trajectory_connection_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
