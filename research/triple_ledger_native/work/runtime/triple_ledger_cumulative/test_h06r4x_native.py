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
 from h06r4u_pretraining import connect_h06r4u_native,MODES,U,CF,ContractSource,LAT,K
 from h06r4v_pretraining import connect_h06r4v_native,TraceSource,native_trace_projections
 src,contracts,_=connect_h06r4u_native(rec,o)
 r99=TraceSource(raw/'month02.bin',month)
 src,rec,report=connect_h06r4v_native(contracts,r99,trace)
 from h06r4w_pretraining import connect_h06r4w_native,scalar_memory
 src,rec,report=connect_h06r4w_native(rec)
 from h06r4x_pretraining import connect_h06r4x_native,POLICIES
 src,rec,report=connect_h06r4x_native(rec,o)
 lanes={};source_connections=source_rows=observations=early=eq_rows=known_checks=0;available=set()
 for key in rec.histories:
    rows=rec.read(key,n-1);assert rows;cnt=0
    for origin in CF:
        blocks=list(rec.source_read(key,origin,n-1));assert blocks
        for z in blocks:
            assert np.all(z['side']==key[1]) and np.all(z['ready']<n-1) and z['reference_only'];assert set(z['grades'])==set(POLICIES);source_rows+=len(z['fill'])
        source_connections+=1
    for p in rec.target_inputs(key,n-1):
        assert not any(x[0] is p['identity'] for x in rec.read(key,p['ready']));early+=1
        if p['own'] is not None and (key[2]<0 or p['peer'] is not None):cnt+=1
        for label,sidekey in [('own',key[:2]),('peer',key[2:])]:
            v=p[label]
            if v is None:continue
            assert (v['book'],v['side'])==sidekey and v['fill']==p['identity'][1];assert v['ready']<=p['ready'] and v['reference_only'];assert v['actual_request']==(sidekey[0]==0) and v['virtual_endpoint']==(sidekey[0]!=0)
            assert v['observed_signed_cash']==v['evidence'][9];assert v['observed_exit']==v['evidence'][10]
            for name,g in v['grades'].items():
                assert g['cash'].shape==(3,) and g['known'].shape==(3,);np.testing.assert_array_equal(g['objective'],g['cash']*(-1 if sidekey[0]==2 else 1));assert np.all(g['exit'][~g['known']]==-1)
                for k in np.flatnonzero(g['known']):
                    f=v['fill'];ex=g['exit'][k];cash=int(q['b'][ex])-int(q['a'][f])-2 if sidekey[1]==0 else int(q['b'][f])-int(q['a'][ex])-2;assert cash==g['cash'][k];known_checks+=1
            if not v['contract_eligible']:assert len(set(v['requests'].values()))==1
            observations+=1;available.add(sidekey)
    lanes[str(key)]=cnt;assert cnt>0,key
    for peer in (False,True):
        eq=rec.daily_equity(key,n-1,peer);eq_rows+=len(eq)
        if peer and key[2]<0:assert not eq
        else:assert eq and all(x['isolated_unit_lot'] and x['reference_only'] for x in eq)
 assert len(available)==6
 st1=np.empty_like(st);o1=np.empty_like(o);d1=np.empty_like(d);assert B(new,'hg_event_read',[P,P,P,P])(h,ptr(st1),ptr(o1),ptr(d1));np.testing.assert_array_equal(st1,st);np.testing.assert_array_equal(o1,o);np.testing.assert_array_equal(d1,d)
 result=dict(status='PASS_H06R4X_NATIVE_FIXTURE',quotes=n,closed=int(d[1]),net_cents=int(o[:,5].sum()),predecessor_execution_parity=True,report=report,covered_lanes=lanes,source_connections=source_connections,source_rows=source_rows,native_ledger_sides=len(available),native_economic_checks=known_checks,recipient_observations=observations,native_isolated_equity_rows=eq_rows,premature_read_rejections=early,fit_called=False,authority_changed=False,scope='February 60,000 quotes; all mature native evidence including 4V-ineligible paths; independent fixed-unit quote marked diagnostics, not account equity')
 (W/'h06r4x_native_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
finally:
 for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
