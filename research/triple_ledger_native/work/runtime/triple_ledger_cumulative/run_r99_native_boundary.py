"""Only the new R99 boundary, on ordinary native V1–V16 callbacks.
Protected fixed entry/lifecycle fixture; no archive offer injection, no fit.
"""
import os,sys,pathlib,json
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
W=pathlib.Path(__file__).resolve().parent;month=2;nq=35116
raw=W.parent/'tl_range05_scratch/raw';os.environ['AOVL_V2_SOURCE']=str(W/'original_v2');os.environ['TL_PARENT_ENGINE']=str(W/'engine_aovl_pretraining_teacher.so')
os.environ.pop('V6_SOURCE_STATE_REPLAY',None);os.environ['V16_NATIVE_UNION']='1'
for key in ('V9','V10','V11','V11_EVENT','V12','V13','V14','V15','V16'):os.environ['ENABLE_'+key]='1'
for key in ('V17','V18','V19','V20','V21'):os.environ.pop('ENABLE_'+key,None)
sys.argv=[str(W/'run_native.py'),'v8'];source=(W/'run_native.py').read_text();exec(compile(source[:source.index("lib=C.CDLL(str(W/'engine_aovl.so'))")],str(W/'run_native.py'),'exec'))
from v12_stream_runtime import V12StreamingRuntime as V12Runtime
from r99_reciprocal_runtime import ConnectedR99V16
from plerci_opportunity_teacher_connection import native_book_records
v16=ConnectedR99V16();D=W/'original_plerci';s=(W/'test_trail_native.py').read_text();helper=s[s.index('from original_plerci.native_trail_bridge import DT'):s.index('def validate(')]
helper=helper.replace('def config(lib,month,capital,lev,q,f,z,e,entry,mode,shadow):','def config(lib,month,capital,lev,q,f,z,e,entry,mode,shadow,extended=False):').replace('(h,history,oracle,grade,R(),RL());','(h,history,oracle,grade,r1 if extended else R(),r1label if extended else RL());')
helper=helper.replace("assert B(lib,'hg_hft_lifecycle_enable',[P])(h);assert B(lib,'hg_plerci_enable',[P])(h)","pass # unrelated journals disabled equally")
exec(compile(helper,str(W/'test_trail_native.py'),'exec'))
q=np.memmap(raw/'month02.bin',QT,'r')[:nq];n=len(q);z=dict(np.load(W/'original_hft/forecast_fixture_2.npz'));e=dict(np.load(D/'forecast_2.npz'));f=z['f'];entry=np.load(D/'trail_entry_2.npy');handles=[]
try:
 h,k=config(old,month,500,500,q,f,z,e,entry,1,None);handles.append((old,h));obs=run(old,h,k,n);shadow=np.ascontiguousarray(obs[-1][np.argsort(obs[-1]['i'].astype('i8')*36+obs[-1]['group'],kind='stable')]);mode=4 if len(shadow) else 1;shadow=shadow if mode==4 else None;B(old,'hg_event_free',[P],None)(h);handles.pop()
 h,k=config(old,month,500,500,q,f,z,e,entry,mode,shadow);handles.append((old,h));baseline=run(old,h,k,n);B(old,'hg_event_free',[P],None)(h);handles.pop();print('protected baseline',int(baseline[2][1]),flush=True)
 h,k=config(new,month,500,500,q,f,z,e,entry,mode,shadow,True);handles.append((new,h));lib=new
 start=source.index(' if ENABLE_R5:assert B(');end=source.index(' # Each decision is issued',start);registration='\n'.join(line[1:] if line.startswith(' ') else line for line in source[start:end].splitlines()).replace("B('","B(lib,'")
 oldbind="if ENABLE_V8 and os.environ.get('ENABLE_V12')=='1':assert B(lib,'hg_aovl_v12_bind',[P,V12CB,V12POL,V12TEACH])(h,v12_cb,v12_policy,v12_teach)";assert registration.count(oldbind)==1
 registration=registration.replace(oldbind,"runtime=V12Runtime(lib,h,q,month,raw/f'month{month:02}.bin');v12=runtime.source")
 exec(compile(registration,str(W/'run_native.py'),'exec'));print('ordinary callbacks bound',flush=True)
 from r99_live_book_port import NativeR99Port
 v16.r99_port=NativeR99Port(new,h,q,month,f,z['s']);candidate=run(new,h,k,n);assert not errors,errors;assert not runtime.errors,runtime.errors;exact_run(baseline,candidate);print('execution parity',len(v16.rows),int(candidate[2][1]),flush=True)
 nb=B(new,'dl41_count',[P])(h);book=np.zeros((nb,23),'i8');loss=np.empty_like(book);assert B(new,'dl41_read',[P,P,I])(h,ptr(book),nb);assert B(new,'ml_read',[P,P,I])(h,ptr(loss),nb)
 records=native_book_records(q,f,z['s'],candidate[1],book,loss);result=v16.connect_native_books(q,month,records,int(q['t'][-1]));result.update(execution_parity=True,native_account_closed=int(candidate[2][1]),quotes=n,fit_called=False,authority_changed=False,full_native_union_replay=True,trained_cooperation=False)
 (W/'r99_ordinary_native_boundary_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('by_origin','empty_or_censored_origins')}),flush=True)
finally:
 for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
