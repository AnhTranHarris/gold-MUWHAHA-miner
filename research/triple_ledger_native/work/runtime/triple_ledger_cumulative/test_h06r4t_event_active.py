"""March active R61 native fill witness. Original frozen protected fixture;
not an independently autonomous R51 entry-generator qualification."""
from pathlib import Path
import os,sys
W=Path(__file__).resolve().parent
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
p=W/'test_trail_native.py';src=p.read_text();src=src[:src.index('results=[]\nfor month')]
src=src.replace("str(W/'engine_aovl.so')","str(W/'engine_aovl_h06r4t_event.so')").replace("str(W.parent/'TL_PLERCI_CANDIDATE/engine_aovl_source_state_research.so')","str(W/'engine_aovl_pretraining_teacher.so')")
src=src.replace("assert B(lib,'hg_hft_lifecycle_enable',[P])(h);assert B(lib,'hg_plerci_enable',[P])(h)","pass")
exec(compile(src,str(p),'exec'))
from lifecycle_ordinary_consumers import activate,NativeLifecycleBookInputs
from h06r4r_event_consumer import EventConsumer,EconomicSource,RaceSource
from h06r4s_event_connection import TransferEventConsumer
from h06r4t_event_connection import R61FillConsumer,verify_downstream
from h06r4p_pretraining import connect_h06r4p_native
from h06r4q_pretraining import connect_h06r4q_native
from h06r4r_pretraining import connect_h06r4r_native
from h06r4s_pretraining import connect_h06r4s_native
from h06r4u_pretraining import connect_h06r4u_native
from h06r4v_pretraining import connect_h06r4v_native
month=3;capital=500;lev=500
raw=W.parent/'tl_range05_scratch/raw';quote_tape=raw/'month03.bin';q=np.fromfile(quote_tape,QT,count=35116);n=len(q)
z=dict(np.load(W/'original_hft/forecast_fixture_3.npz'));e=dict(np.load(D/'forecast_3.npz'));f=z['f'];s=z['s'];entry=np.load(D/'trail_entry_3.npy');handles=[]
try:
 h,k=config(old,month,capital,lev,q,f,z,e,entry,1,None);handles.append((old,h));obs=run(old,h,k,n);shadow=np.ascontiguousarray(obs[-1][np.argsort(obs[-1]['i'].astype('i8')*36+obs[-1]['group'],kind='stable')]);assert len(shadow)>0
 B(old,'hg_event_free',[P],None)(h);handles.pop()
 h,k=config(old,month,capital,lev,q,f,z,e,entry,4,shadow);handles.append((old,h));baseline=run(old,h,k,n);B(old,'hg_event_free',[P],None)(h);handles.pop()
 h,k=config(new,month,capital,lev,q,f,z,e,entry,4,shadow);handles.append((new,h));activate(new,h)
 live4r=EventConsumer(new,h,EconomicSource(RaceSource(quote_tape,month)));live4s=TransferEventConsumer(live4r.source,live4r.journal);live4r.sink=live4s.receive
 live4t=R61FillConsumer(new,h,quote_tape,month,n)
 try:candidate=run(new,h,k,n)
 except Exception:print('callback errors',live4r.error,live4t.error,flush=True);raise
 exact_run(baseline,candidate);st,o,d,*_=candidate;book=NativeLifecycleBookInputs(new,h,f,s)
 r99,_,_=connect_h06r4p_native(new,h,book,quote_tape,month,n-1)
 race_source,race,_=connect_h06r4q_native(new,h,book,quote_tape,month,n-1,o,r99)
 es,er,_=connect_h06r4r_native(race_source,race);report4r=live4r.connect_matured(er);ts,tr,_=connect_h06r4s_native(es,er);report4s=live4s.connect_matured(tr);live4r.close()
 trace,rec,report=live4t.connect(book,n-1);cs,cr,_=connect_h06r4u_native(rec,o);ls,lr,_=connect_h06r4v_native(cr,r99,trace);report.update(verify_downstream(trace,lr))
 switched=int(sum(v is not None and v['selected_side']!=trace.original.z['base'][v['index']] for v in trace.records.values()))
 assert switched>0 and report['recipient_lanes']==30 and report['recipient_origins']==54 and report['matched_matured_links']>0
 report.update(status='PASS_ACTIVE_R61_FILL_NATIVE',month=month,quotes=n,closed=int(d[1]),net_cents=int(o[:,5].sum()),native_source_switch_witnesses=switched,predecessor_execution_parity=True,inherited_4r=report4r,inherited_4s=report4s)
 (W/'h06r4t_event_active_receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
finally:
 for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
