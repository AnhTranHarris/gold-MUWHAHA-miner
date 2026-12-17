"""Connect original H02 reference evidence to native strict book recipients.
Focused authentic anchors, full original source population through the diagnostic frontier.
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
 book=NativeLifecycleBookInputs(new,h,f,s)
 from h02_reference_connection import H02Reference,H02Recipients,VARIANTS,SCHEDULES
 ref=H02Reference(W.parent/'work_route/raw/month02.bin',2)
 # Retain the complete original source schedule for inference. Materialize
 # only matched diagnostic anchors for this native delivery witness.
 source=ref.q;selected=[];by_side={0:[],1:[]}
 original_fills=set(map(int,__import__('h02_reference_connection').freeze.load_entries(2,'R99 broad')['fill_ordinal']))
 for id,trade in book.ids.items():
  side=int(s[id]);fill=int(f[id])
  if fill not in original_fills or len(by_side[side])>=3:continue
  a=np.empty(36,'i8')
  if not book.native(h,trade,0,side,0,n-1,ptr(a)):continue
  if not all(book.native(h,trade,b,s0,2,n-1,ptr(a)) for b in (1,2) for s0 in (0,1)):continue
  by_side[side].append(fill);selected.append(fill)
 assert all(by_side.values()),by_side
 rows=[];source_results=[]
 for variant in VARIANTS:
  for schedule in SCHEDULES:
   source_results.append(ref.replay(variant,schedule,n,rows.append,selected))
 # The native reference recipient uses the same strict book identity and
 # cutoff as the other cumulative specialist consumers.
 receiver=H02Recipients(ref,n,rows);result=receiver.connect(new,h,book,n-1,witness_limit=8)
 assert result['recipient_lanes']==30 and result['deliveries']==240,result
 result.update(status='PASS_H02_NATIVE_REFERENCE_CONNECTION',quotes=n,closed=int(d[1]),execution_parity=True,actual_cash_reconciled=True,selected_anchors=by_side,source_scenarios=source_results,scope='native H02 source-reference delivery; focused genuine anchors, both original variants, three original schedules; no H02 policy authority')
 (W/'h02_native_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)

finally:
 for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
