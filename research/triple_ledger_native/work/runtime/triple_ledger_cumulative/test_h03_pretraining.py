"""One authentic, ordinary-engine H02 learning-input witness. No training."""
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
 h,k=config(new,month,capital,lev,q,f,z,e,entry,4,shadow);handles.append((new,h));activate(new,h);candidate=run(new,h,k,n)
 st,o,d,*_=candidate;assert sum(o[:,5])==round(st[0]-capital*100)
 previous=json.loads((W/'h02_native_receipt.json').read_text());assert int(d[1])==previous['closed']==214
 book=NativeLifecycleBookInputs(new,h,f,s)
 from ordinary_h03_connection import connect_h03_native,refine_job_inputs
 from h03_pretraining import FAMILIES,H03Source
 source,receiver,result=connect_h03_native(new,h,book,raw/'month02.bin',month,n-1,witness_limit=2,verify_refine=True)
 assert all(all(counts.get(v,0)>0 for v in FAMILIES) for counts in result['lanes'].values()),result
 assert result['deliveries']==30*len(FAMILIES)*2
 early=0
 for key in receiver.histories:
    for row in receiver.read(key,n-1):
        assert not any(x is row for x in receiver.read(key,row.ready))
        assert not row.own.flags.writeable and not row.reference.labels.flags.writeable
        if row.peer is not None:assert not row.peer.flags.writeable
        early+=1
    # Each recipient gets the original source-only prior, without assigning it native cash.
    assert receiver.source_read(key,n-1)
 # Original refine learner argument extraction on all eligible source rows in the same prefix.
 rr=[];source.refine_targets(n-1,rr.append)
 jobs=list(refine_job_inputs(source,rr,month+1));assert len(jobs)==42 and all(x['xx'].shape==(x['rows'],44) for x in jobs)
 # Verify actual book/peer/source labels cannot modify native account state.
 st1=np.empty_like(st);o1=np.empty_like(o);d1=np.empty_like(d)
 assert B(new,'hg_event_read',[P,P,P,P])(h,ptr(st1),ptr(o1),ptr(d1))
 np.testing.assert_array_equal(st1,st);np.testing.assert_array_equal(o1,o);np.testing.assert_array_equal(d1,d)
 fit=[];guards=0
 for m in range(1,10):
    a=source if m==month else H03Source(raw/f'month{m:02}.bin',m)
    for family in ('competing','source_transfer')+ (('refine',) if m<9 else ()):
        job=a.original_fit_inputs(family,m+1)
        try:a.original_fit_inputs(family,m)
        except ValueError:guards+=1
        else:raise AssertionError('same-month fit input allowed')
        if family=='refine':fit.append(dict(month=m,family=family,training=len(job['train_f']),calibration=len(job['cal_f']),split_ms=job['split_ms']))
        else:fit.append(dict(month=m,family=family,source_rows=len(job['f']),table_width=job['table_width'],usememory=job['usememory']))
    del a
 result.update(status='PASS_H03_ORIGINAL_PRETRAINING_CONNECTION',quotes=n,closed=int(d[1]),net_cents=int(o[:,5].sum()),account_and_decisions_unchanged=True,premature_rejections=early,source_fit_contracts=fit,same_month_rejections=guards,refine_callable_jobs=[{k:v for k,v in x.items() if k not in ('xx','yy','reg')} for x in jobs],scope='original H03 research-reference source and native own/peer book inputs; all three workflows, no fitting or policy promotion')
 (W/'h03_pretraining_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
finally:
 for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
