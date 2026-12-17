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
 from h06r4c_pretraining import connect_h06r4c_native,FAMILIES
 source,receiver,report=connect_h06r4c_native(new,h,book,raw/'month02.bin',month,n-1,witness_limit=2)
 assert len(report['lanes'])==30
 assert all(all(v.get(f,0)==2 for f in FAMILIES) for v in report['lanes'].values()),report
 grid=receiver.native_grid;checks=jobs=nonempty=0
 for key in receiver.histories:
    assert receiver.source_read(key,n-1)
    for row in receiver.read(key,n-1):
        assert not any(x is row for x in receiver.read(key,row.ready));checks+=1
    assert grid.read(key,n-1),key
    for row in grid.read(key,n-1):
        assert not any(x is row for x in grid.read(key,row[3]));assert tuple(row[1]['evidence'][4:6])==key[:2]
        if key[2]>=0:assert tuple(row[2]['evidence'][4:6])==key[2:]
    for peer in (False,True) if key[2]>=0 else (False,):
        for inp in grid.fit_arguments(key,n-1,peer):
            assert len(inp['x'])==len(inp['y'])==len(inp['event']);assert not inp['x'].flags.writeable
            np.testing.assert_array_equal(inp['book_objective'],-inp['signed_book_cash'] if inp['book']==2 else inp['signed_book_cash'])
            jobs+=1;nonempty+=int(len(inp['y'])>0)
 assert nonempty>0
 print('native lanes',len(grid.histories),'recipient deliveries',checks,'native callable jobs',jobs,'nonempty',nonempty,flush=True)
 st1=np.empty_like(st);o1=np.empty_like(o);d1=np.empty_like(d)
 assert B(new,'hg_event_read',[P,P,P,P])(h,ptr(st1),ptr(o1),ptr(d1))
 np.testing.assert_array_equal(st1,st);np.testing.assert_array_equal(o1,o);np.testing.assert_array_equal(d1,d)
 result=dict(status='PASS_H06R4C_NATIVE_PRETRAINING_CONNECTION',quotes=n,closed=int(d[1]),net_cents=int(o[:,5].sum()),predecessor_execution_parity=True,account_and_decisions_unchanged=True,recipient_inputs=checks,native_fit_argument_jobs=jobs,nonempty_jobs=nonempty,report=report,fit_called=False,authority_changed=False,scope='focused protected native lifecycle fixture; full combined entry callback replay not repeated')
 (W/'h06r4c_native_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='report'}),flush=True)
finally:
 for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
