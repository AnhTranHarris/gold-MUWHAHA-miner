"""Combined H04–H06 ordinary-engine connection witness. No training."""
from pathlib import Path
import os,sys
W=Path(__file__).resolve().parent
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
p=W/'test_trail_native.py';src=p.read_text();src=src[:src.index('results=[]\nfor month')]
src=src.replace("str(W/'engine_aovl.so')","str(W/'engine_aovl_pretraining_lifecycle.so')").replace("str(W.parent/'TL_PLERCI_CANDIDATE/engine_aovl_source_state_research.so')","str(W/'engine_aovl_pretraining_teacher.so')")
src=src.replace("assert B(lib,'hg_hft_lifecycle_enable',[P])(h);assert B(lib,'hg_plerci_enable',[P])(h)","pass")
exec(compile(src,str(p),'exec'))
from lifecycle_ordinary_consumers import activate,NativeLifecycleBookInputs
month=2;capital=500;lev=500
raw=W.parent/'tl_range05_scratch/raw';q=np.fromfile(raw/'month02.bin',QT,count=60000);n=len(q)
z=dict(np.load(W/'original_hft/watchdog_fixture_2.npz'));e=dict(np.load(D/'watchdog_forecast_2.npz'));f=z['f'];s=z['s'];entry=np.load(D/'watchdog_entry_2.npy')
assert hashlib.sha256(q.tobytes()).hexdigest()==json.loads((D/'watchdog_fixture_receipt.json').read_text())['quote_prefix_sha256']
handles=[]
try:
 h,k=config(new,month,capital,lev,q,f,z,e,entry,1,None);handles.append((new,h));obs=run(new,h,k,n);shadow=np.ascontiguousarray(obs[-1][np.argsort(obs[-1]['i'].astype('i8')*36+obs[-1]['group'],kind='stable')]);assert len(shadow)>0
 B(new,'hg_event_free',[P],None)(h);handles.pop()
 h,k=config(old,month,capital,lev,q,f,z,e,entry,4,shadow);handles.append((old,h));baseline=run(old,h,k,n)
 B(old,'hg_event_free',[P],None)(h);handles.pop()
 h,k=config(new,month,capital,lev,q,f,z,e,entry,4,shadow);handles.append((new,h));activate(new,h);candidate=run(new,h,k,n);exact_run(baseline,candidate)
 st,o,d,*_=candidate;assert sum(o[:,5])==round(st[0]-capital*100)
 previous=json.loads((W/'h02_native_receipt.json').read_text());assert int(d[1])==previous['closed']==214
 book=NativeLifecycleBookInputs(new,h,f,s)
 from h06r4t_pretraining import connect_h06r4t_native,R61TraceSource
 trace,rec,report=connect_h06r4t_native(new,h,book,raw/'month02.bin',month,n-1)
 matched=unmatched=peer_matches=early=source_lanes=0;coverage={}
 for key in rec.histories:
    rows=rec.read(key,n-1);assert rows;source_rec=next(rec.source_read(key,n-1));assert source_rec['side']==key[1];source_lanes+=1
    cov=0
    for p in rec.target_inputs(key,n-1):
        assert not any(x[0] is p['identity'] for x in rec.read(key,p['ready']));early+=1
        assert tuple(p['own_evidence'][4:6])==key[:2] and p['own_signed_cash']==p['own_evidence'][9] and p['own_objective']==(-1 if key[0]==2 else 1)*p['own_signed_cash']
        a,b=p['own_trace'],p['peer_trace']
        if a is None:assert b is None;unmatched+=1;continue
        matched+=1;cov+=1;assert a['fill']==p['identity'][1] and a['side']==key[1] and a['decision']==a['fill']-1 and a['ready']<p['ready'];assert trace.at(a['fill'],a['side'],a['ready']) is None
        assert a['basis'].shape==(161,) and a['directional_change'].shape==(80,) and a['quote_features'].shape==(60,) and a['prediction'].shape==(9,) and np.isfinite(a['prediction']).all();assert not a['basis'].flags.writeable;assert not a['switch_enabled'] and a['selected_side']==a['parent_side']
        if b is not None:assert b['side']==key[3] and b['fill']==a['fill'] and tuple(p['peer_evidence'][4:6])==key[2:];peer_matches+=1
    assert cov>0,key;coverage[str(key)]=cov
 # Test original January cold start and active R61 March/April frozen source prefix, with no synthetic native membership.
 other={}
 for m in (1,3,4,5,6,7,8,9):
    src=R61TraceSource(raw/f'month{m:02}.bin',m,60000);z=src.z;assert len(z['f'])>0;rr=src.at(int(z['f'][0]),0,60000)
    if m==1:assert np.isnan(rr['scores']).all() and np.isnan(rr['prediction']).all() and not rr['switch_enabled']
    else:assert np.isfinite(rr['scores']).all() and np.isfinite(rr['prediction']).all() and rr['switch_enabled']
    other[str(m)]=dict(records=len(z['f']),switched=int((z['base']!=z['side']).sum()))
 st1=np.empty_like(st);o1=np.empty_like(o);d1=np.empty_like(d);assert B(new,'hg_event_read',[P,P,P,P])(h,ptr(st1),ptr(o1),ptr(d1));np.testing.assert_array_equal(st1,st);np.testing.assert_array_equal(o1,o);np.testing.assert_array_equal(d1,d)
 result=dict(status='PASS_H06R4T_NATIVE_FIXTURE',quotes=n,closed=int(d[1]),net_cents=int(o[:,5].sum()),predecessor_execution_parity=True,report=report,matched_native_lane_deliveries=matched,unmatched_native_lane_deliveries=unmatched,peer_trace_deliveries=peer_matches,source_lanes=source_lanes,covered_lanes=coverage,premature_rejections=early,other_source_prefixes=other,fit_called=False,authority_changed=False,scope='focused February native fixture; 9 source trace months independently reproduced')
 (W/'h06r4t_native_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
finally:
 for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
