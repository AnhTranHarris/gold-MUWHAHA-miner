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
 src,rec,report=connect_h06r4u_native(rec,o);lane_counts={};jobs=0;eligible_jobs=0;source_connections=0;source_rows=0;native_checks=0;unknown=0;observations=0;early=0
 for key in rec.histories:
    rows=rec.read(key,n-1);assert rows;cnt=0
    for origin in ('source',*CF):
        z=rec.source_read(key,origin,n-1);assert np.all(z['s']==key[1]) and np.all(z['ready']<n-1) and z['reference_only'];source_connections+=1;source_rows+=len(z['f'])
    for p in rec.target_inputs(key,n-1):
        assert not any(x[0] is p['identity'] for x in rec.read(key,p['ready']));early+=1
        if p['own'] is not None and (key[2]<0 or p['peer'] is not None):cnt+=1
        for label,sidekey in [('own',key[:2]),('peer',key[2:])]:
            v=p[label]
            if v is None:continue
            assert (v['book'],v['side'])==sidekey;assert v['fill']==p['identity'][1];assert v['event']<v['boundary']<=v['ready']<=p['ready'];assert v['actual_request']==(sidekey[0]==0);assert v['objective']==(-1 if sidekey[0]==2 else 1)*v['observed_signed_cash'];z=v['source_inputs'];assert z['v'].shape==z['k'].shape==(1,3,13);assert z['x'].shape==(1,18);assert not z['x'].flags.writeable;assert not z['k'].flags.writeable;unknown+=int((~z['k']).sum());observations+=1
            assert z['req'][0,0]==z['o'][0];assert z['bar'].shape==(1,13,2);assert np.all(z['bar'][0,1:,0]>z['bar'][0,1:,1]);assert set(v['reference_requests'])==set(MODES);assert all(r==z['r'][0] for r in v['reference_requests'].values())
    lane_counts[str(key)]=cnt;assert cnt>0,key
    for mode in MODES:
        for peer in (False,True):
            rr=list(rec.learner_arguments(key,n-1,mode,peer));jobs+=len(rr);eligible_jobs+=sum(x['enabled'] for x in rr)
            if peer and key[2]<0:assert not rr
            else:assert len(rr)==14 and all(x['x'].shape[1]==33 and x['group']//2==(key[3] if peer else key[1]) and x['objective_sign']==(-1 if (key[2] if peer else key[0])==2 else 1) for x in rr)
 # Prefix and scalar contract checks over all distinct eligible native paths, with their actual boundaries.
 for v in rec.cache.values():
    if v is None:continue
    z=v['source_inputs'];k=v['event']+1;xx,oo,_,bb,_=U['scan'](rec.q[:k],rec.gap[:k],z['f'],z['s'],z['r'],False);np.testing.assert_array_equal(xx,z['x']);np.testing.assert_array_equal(oo,z['o']);np.testing.assert_array_equal(bb,z['bar']);native_checks+=44
 st1=np.empty_like(st);o1=np.empty_like(o);d1=np.empty_like(d);assert B(new,'hg_event_read',[P,P,P,P])(h,ptr(st1),ptr(o1),ptr(d1));np.testing.assert_array_equal(st1,st);np.testing.assert_array_equal(o1,o);np.testing.assert_array_equal(d1,d)
 result=dict(status='PASS_H06R4U_NATIVE_FIXTURE',quotes=n,closed=int(d[1]),net_cents=int(o[:,5].sum()),predecessor_execution_parity=True,report=report,covered_lanes=lane_counts,source_connections=source_connections,source_rows=source_rows,native_prefix_coordinates=native_checks,recipient_observations=observations,unresolved_action_latency_deliveries=unknown,learner_argument_groups=jobs,eligible_learner_argument_groups=eligible_jobs,premature_read_rejections=early,fit_called=False,authority_changed=False,scope='February 60,000 quote native fixture; original fixed/adaptive branches only; 4V ledger and 4W memory separate')
 (W/'h06r4u_native_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
finally:
 for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
