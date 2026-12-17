"""Targeted ordinary binary verification with original frozen Feb quote-gap fixture.
No repeated V1-V21 source inference, no model fitting, no general replay override.
"""
from pathlib import Path
import os,sys
W=Path(__file__).resolve().parent
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
p=W/'test_trail_native.py';src=p.read_text();src=src[:src.index('results=[]\nfor month')]
src=src.replace("str(W/'engine_aovl.so')","str(W/'engine_aovl_pretraining_lifecycle.so')").replace("str(W.parent/'TL_PLERCI_CANDIDATE/engine_aovl_source_state_research.so')","str(W/'engine_aovl_pretraining_teacher.so')")
src=src.replace("assert B(lib,'hg_hft_lifecycle_enable',[P])(h);assert B(lib,'hg_plerci_enable',[P])(h)","pass")
exec(compile(src,str(p),'exec'))
from lifecycle_ordinary_consumers import activate,LifecycleConsumers,NativeLifecycleBookInputs
month=2;capital=500;lev=500
q=np.fromfile(W.parent/'work_route/raw/month02.bin',QT,count=60000);n=len(q)
z=dict(np.load(W/'original_hft/watchdog_fixture_2.npz'));e=dict(np.load(D/'watchdog_forecast_2.npz'));f=z['f'];s=z['s'];entry=np.load(D/'watchdog_entry_2.npy')
assert hashlib.sha256(q.tobytes()).hexdigest()==json.loads((D/'watchdog_fixture_receipt.json').read_text())['quote_prefix_sha256']
handles=[]
try:
 h,k=config(old,month,capital,lev,q,f,z,e,entry,1,None);handles.append((old,h));obs=run(old,h,k,n);shadow=np.ascontiguousarray(obs[-1][np.argsort(obs[-1]['i'].astype('i8')*36+obs[-1]['group'],kind='stable')]);assert len(shadow)>0
 B(old,'hg_event_free',[P],None)(h);handles.pop()
 h,k=config(old,month,capital,lev,q,f,z,e,entry,4,shadow);handles.append((old,h));baseline=run(old,h,k,n);B(old,'hg_event_free',[P],None)(h);handles.pop()
 print('baseline',n,int(baseline[2][1]),flush=True)
 h,k=config(new,month,capital,lev,q,f,z,e,entry,4,shadow);handles.append((new,h));activate(new,h);candidate=run(new,h,k,n);exact_run(baseline,candidate);print('ordinary protected execution parity',int(candidate[2][1]),flush=True)
 # Compare reservation traces and verify settlement account cash independently.
 st,o,d,*_=candidate;assert sum(o[:,5])==round(st[0]-capital*100)
 book=NativeLifecycleBookInputs(new,h,f,s);consumer=LifecycleConsumers(new,h,q,f,s,book)
 result=consumer.capture(n-1,witness_limit=8)
 result.update(status='PASS_FOCUSED_ORDINARY_LIFECYCLE_CONNECTION',month=month,quotes=n,closed=int(d[1]),execution_parity=True,cash_reconciled=True,source_quote_sha256=hashlib.sha256(q.tobytes()).hexdigest(),scope='original Feb 60k watchdog fixture; not V1-V21 combined replay')
 for name in ('HFT','PLERCI','TRAIL','R03','WATCHDOG'):
  x=result['families'][name];assert x['mature']>0 and x['deliveries']>0,(name,x)
  if name!='WATCHDOG':assert x['book_bound_deliveries']>0,(name,x)
 (W/'ordinary_lifecycle_focused_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:{f:x[f] for f in ('mature','deliveries','book_bound_deliveries','recipient_lanes_exercised')} for k,x in result['families'].items()}),flush=True)
finally:
 for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
