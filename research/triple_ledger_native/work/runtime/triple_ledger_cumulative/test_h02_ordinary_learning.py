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
from h02_learning_connection import H02Targets,H02LearningRecipients,VARIANTS,freeze
month=2;capital=500;lev=500
raw=W.parent/'tl_range05_scratch/raw';q=np.fromfile(raw/'month02.bin',QT,count=60000);n=len(q)
z=dict(np.load(W/'original_hft/watchdog_fixture_2.npz'));e=dict(np.load(D/'watchdog_forecast_2.npz'));f=z['f'];s=z['s'];entry=np.load(D/'watchdog_entry_2.npy')
assert hashlib.sha256(q.tobytes()).hexdigest()==json.loads((D/'watchdog_fixture_receipt.json').read_text())['quote_prefix_sha256']
ref=H02Targets(raw/'month02.bin',2);records=[];source=[]
for variant in VARIANTS:
    source.append(ref.collect(variant,n,records.append));print(source[-1],flush=True)
assert all(r['delivered_rows']>0 for r in source)
# Check original fit argument contracts across all 9 complete populations, no call.
fit=[];guard=0
for m in range(1,10):
    prior=ref if m==2 else H02Targets(raw/f'month{m:02}.bin',m)
    for v in VARIANTS:
        args=prior.original_fit_inputs(v,m+1)
        try:prior.original_fit_inputs(v,m)
        except ValueError:guard+=1
        else:raise AssertionError('same-month teacher permitted')
        fit.append(dict(month=m,variant=v,rows=len(args['f']),quotes=len(args['q']),table_width=args['table_width'],stat_columns=args['stat_columns']))
    del prior
print('source callable contracts',len(fit),'chronology rejects',guard,flush=True)
handles=[]
try:
 h,k=config(new,month,capital,lev,q,f,z,e,entry,1,None);handles.append((new,h));obs=run(new,h,k,n);shadow=np.ascontiguousarray(obs[-1][np.argsort(obs[-1]['i'].astype('i8')*36+obs[-1]['group'],kind='stable')]);assert len(shadow)>0
 B(new,'hg_event_free',[P],None)(h);handles.pop()
 h,k=config(new,month,capital,lev,q,f,z,e,entry,4,shadow);handles.append((new,h));activate(new,h);candidate=run(new,h,k,n)
 st,o,d,*_=candidate;assert sum(o[:,5])==round(st[0]-capital*100)
 previous=json.loads((W/'h02_native_receipt.json').read_text());assert int(d[1])==previous['closed']==214
 book=NativeLifecycleBookInputs(new,h,f,s)
 from ordinary_h02_connection import connect_h02_native
 reference,receiver,combined=connect_h02_native(new,h,book,raw/'month02.bin',month,n-1,witness_limit=2)
 result=combined['learning'];assert all(all(v>0 for v in counts.values()) for counts in result['lanes'].values()),result
 assert result['deliveries']==120 and combined['reference']['recipient_lanes']==30
 result['ordinary_reference_deliveries']=combined['reference']['deliveries']
 result['ordinary_source_targets']=combined['source_targets']
 # Read-only native consumers cannot mutate account or decision state.
 st1=np.empty_like(st);o1=np.empty_like(o);d1=np.empty_like(d)
 assert B(new,'hg_event_read',[P,P,P,P])(h,ptr(st1),ptr(o1),ptr(d1))
 np.testing.assert_array_equal(st1,st);np.testing.assert_array_equal(o1,o);np.testing.assert_array_equal(d1,d)
 # Immutable evidence, source and own/peer labels in different domains.
 for key in receiver.histories:
    for item in receiver.read(key,n-1):
        assert not item.own.flags.writeable and not item.reference.contributions.flags.writeable
        if item.peer is not None:assert not item.peer.flags.writeable
 result.update(status='PASS_H02_ORIGINAL_LEARNING_INPUT_CONNECTION',quotes=n,closed=int(d[1]),net_cents=int(o[:,5].sum()),account_and_decisions_unchanged=True,source_scenarios=source,original_fit_contracts=fit,same_month_rejections=guard,scope='original H02 source targets and strict native book evidence; focused pretraining witness; no table fitting or authority')
 (W/'h02_ordinary_learning_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
finally:
 for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
