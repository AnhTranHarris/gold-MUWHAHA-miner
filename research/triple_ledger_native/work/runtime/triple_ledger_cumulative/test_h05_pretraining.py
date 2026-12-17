"""H05 ordinary-engine lifecycle connection witness. No training."""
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
 from ordinary_h05_connection import connect_h05_native
 from h05_pretraining import FAMILIES,H05Source,lib,ptr,E
 source,receiver,result=connect_h05_native(new,h,book,raw/'month02.bin',month,n-1,witness_limit=2)
 print(result,flush=True)
 assert all(all(counts.get(v,0)>0 for v in FAMILIES) for counts in result['lanes'].values()),result
 early=0;bookcounts={}
 for key in receiver.histories:
    for row,inp in zip(receiver.read(key,n-1),receiver.learner_inputs(key,n-1)):
        assert not any(x is row for x in receiver.read(key,row.ready))
        assert not row.own.flags.writeable and not row.reference.labels.flags.writeable
        assert inp.own_signed_cash==row.own[9] and inp.own_objective_value==(-row.own[9] if key[0]==2 else row.own[9]);assert inp.recipient==key
        if row.peer is not None:assert not row.peer.flags.writeable and inp.peer_signed_cash==row.peer[9]
        early+=1
    assert receiver.source_read(key,n-1)
    bookcounts[str(key)]=len(tuple(receiver.learner_inputs(key,n-1)))
 st1=np.empty_like(st);o1=np.empty_like(o);d1=np.empty_like(d)
 assert B(new,'hg_event_read',[P,P,P,P])(h,ptr(st1),ptr(o1),ptr(d1))
 np.testing.assert_array_equal(st1,st);np.testing.assert_array_equal(o1,o);np.testing.assert_array_equal(d1,d)
 # Prefix-causal inference: forecasts and strict mature source outcomes compare
 # bit-exactly when later quotes are appended. Original source request boundary.
 checked=0
 for origin in ('R99 broad','R64 balanced','R61 broad','source'):
    a=[];b=[]
    selected=None if origin=='source' else set(sorted(receiver.byfill)[:20])
    source.replay(origin,30000,a.append,selected);source.replay(origin,n-1,b.append,selected)
    def key(r):return (r.family,r.origin,r.fill,r.side,r.event,r.ready,tuple(r.identity))
    # source anchor identities unique by original ordinal index, not price or timestamp
    later={key(r):r for r in b if r.ready<30000};assert len(later)==len(a),(origin,len(a),len(later))
    for r in a:
        v=later[key(r)];np.testing.assert_array_equal(v.features,r.features);np.testing.assert_array_equal(v.extra,r.extra)
        if r.family.endswith("_forecast"):np.testing.assert_allclose(v.labels,r.labels,rtol=1e-12,atol=1e-12)
        else:np.testing.assert_array_equal(v.labels,r.labels)
        checked+=1
 # Observer is an additive copy of the original sample function, with only
 # the extra observed ordinal. Compare its inputs/labels against the original.
 q0,ff,ss,rf,*_=source.portfolio('R99 broad',n-1);ff,ss,rf=ff[::4].copy(),ss[::4].copy(),rf[::4].copy()
 zz,yy,gg,oo,ev=source.sample_data(q0,ff,ss,rf);cap=len(ff)*80
 zx=np.empty((cap,E),'f4');yx=np.empty((cap,5),'i4');gx=np.empty(cap,'i4');ox=np.empty(cap,'i4')
 count=lib.samples(ptr(q0),len(q0),ptr(ff),ptr(ss),ptr(rf),len(ff),ptr(zx),ptr(yx),ptr(gx),ptr(ox),cap);assert count==len(zz)
 for aa,bb in zip((zz,yy,gg,oo),(zx[:count],yx[:count],gx[:count],ox[:count])):np.testing.assert_array_equal(aa,bb)
 assert np.all(ev>ff[oo]);result['original_sample_observer_rows']=count
 # Native account and ordinary state remain unchanged after read-only consumption.
 result.update(status='PASS_H05_PRETRAINING_CONNECTION',quotes=n,closed=int(d[1]),net_cents=int(o[:,5].sum()),account_and_decisions_unchanged=True,premature_rejections=early,prefix_records=checked,learner_input_counts=bookcounts,scope='original cost-conditioned portfolio, event residual and lifecycle atlas; frozen reference-only policies; all six native specialists, no fits')
 (W/'h05_native_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
finally:
 for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
