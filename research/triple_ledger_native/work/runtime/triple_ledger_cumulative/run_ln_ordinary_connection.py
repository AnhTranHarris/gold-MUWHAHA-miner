"""Run recovered V12 historical callbacks alongside the protected V5 lifecycle.
Frozen predicted-side schedule, not retrospective side oracle. Ordinary binary; no research journals: V6 source-state replay and archived V16 offer injection
are NOT enabled. No new fitting or order authority. The ordinary protected
execution policy is compared to the same execution path without extra evidence.
"""
import os,sys,pathlib,json
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
W=pathlib.Path(__file__).resolve().parent
month=int(sys.argv[1]) if len(sys.argv)>1 else 3
nq=int(sys.argv[2]) if len(sys.argv)>2 else -1
cache_root=pathlib.Path(os.environ.get('TL_FULL_CACHE',str(W.parent/'tl_full_v12_cache')))
protected=W.parent/'V5R03_PROTECTED'
raw=W.parent/'tl_range05_scratch/raw'
os.environ['AOVL_V2_SOURCE']=str(W/'original_v2')
os.environ.pop('V6_SOURCE_STATE_REPLAY',None);os.environ['V16_NATIVE_UNION']='1'
for key in ('V9','V10','V11','V11_EVENT','V12','V13','V14','V15','V16','V17','V18','V19','V20','V21'):os.environ['ENABLE_'+key]='1'
sys.argv=[str(W/'run_native.py'),'v8']
source=(W/'run_native.py').read_text();exec(compile(source[:source.index("lib=C.CDLL(str(W/'engine_aovl.so'))")],str(W/'run_native.py'),'exec'))
from v12_stream_runtime import V12StreamingRuntime as V12Runtime
from v12_signed_economic_inputs import SignedEconomicLearnerInputs as LearnerInputs
from v16_stream_exact import StreamingV16
v16=StreamingV16()
# Reuse the inherited V5 config/settlement routines exactly, with a separate
# extended evidence binding instead of the base V1-only binding for candidate.
D=W/'original_plerci';s=(W/'test_trail_native.py').read_text();a=s.index('from original_plerci.native_trail_bridge import DT');b=s.index('def validate(');helper=s[a:b]
# ordinary engine_aovl.so retained
helper=helper.replace("str(W.parent/'TL_PLERCI_CANDIDATE/engine_aovl_source_state_research.so')","str(W.parent/'TL_R66_R68_CANDIDATE/engine_aovl_source_state_research.so')")
helper=helper.replace('def config(lib,month,capital,lev,q,f,z,e,entry,mode,shadow):','def config(lib,month,capital,lev,q,f,z,e,entry,mode,shadow,extended=False):')
helper=helper.replace('(h,history,oracle,grade,R(),RL());','(h,history,oracle,grade,r1 if extended else R(),r1label if extended else RL());')
helper=helper.replace("assert B(lib,'hg_hft_lifecycle_enable',[P])(h);assert B(lib,'hg_plerci_enable',[P])(h)","pass # journals are not execution policy")
# Original protected month-dependent lifecycle, not the earlier February/March fixture.
helper=helper.replace("B(lib,'configure_hold',[P,P,P,P,I],None)(*[ptr(z[k]) for k in ['h7off','h7act','h7trend','h7pred']],3)","B(lib,'configure_hold',[P,P,P,P,I],None)(*([ptr(z[k]) for k in ['h7off','h7act','h7trend','h7pred']] if month>=2 else [None]*4),3 if month>=2 else 0)")
helper=helper.replace("ptr(e['ep']),ptr(xp),1)","ptr(e['ep']),ptr(xp),int(month>=2))")
helper=helper.replace("(None,None,None,0,0)\n cbfn,counts0,err,sup=make(month,None,None,lambda v:None)","(*((ptr(protection.cliff['nodes']),ptr(protection.cliff['roots']),ptr(protection.cliff['ends']),6,0) if protection.cliff is not None else (None,None,None,0,0)))\n protection.errors=[];protection.n_release=protection.n_veto=0\n cbfn,counts0,err,sup=make(month,protection,release_callback,lambda v:None)")
helper=helper.replace("if month>=3 and sup['models'] else None","if month>=4 or (month>=3 and sup['models']) else None")
helper=helper.replace("float(e['buffer']),13,1,int(f[0])","float(e['buffer']),13 if month>=2 else 0,1,int(f[0])")
exec(compile(helper,str(W/'test_trail_native.py'),'exec'))
assert not hasattr(new,'hg_aovl_v6_enable_source_state_replay')
from v12_full_month_inputs_archive_parity import prepare
from r66_r68_connection import HistoricalV12
source_tape=raw/f'month{month:02}.bin';auth=HistoricalV12(source_tape,month);q=np.memmap(source_tape,QT,'r');q=q if nq<0 else q[:nq];auth.verify_prefix(q);del auth;n=len(q)
z,e,entry,protection,release_callback=prepare(month,q,W.parent/'tl_gram_scratch',cache_root/f'm{month:02}_{n}',protected);f=z['f'];N=len(f);assert N>0
handles=[]
try:
 h,k=config(old,month,500,500,q,f,z,e,entry,1 if month>=2 else 0,None);handles.append((old,h));obs=run(old,h,k,n);shadow=np.ascontiguousarray(obs[-1][np.argsort(obs[-1]['i'].astype('i8')*36+obs[-1]['group'],kind='stable')]);mode=4 if len(shadow) else (1 if month>=2 else 0);shadow=shadow if mode==4 else None
 B(old,'hg_event_free',[P],None)(h);handles.pop();del obs
 h,k=config(old,month,500,500,q,f,z,e,entry,mode,shadow);handles.append((old,h));baseline=run(old,h,k,n)
 B(old,'hg_event_free',[P],None)(h);handles.pop()
 h,k=config(new,month,500,500,q,f,z,e,entry,mode,shadow,True);handles.append((new,h));lib=new
 # Bind each inherited V1–V21 callback in its original order. No research
 # source-state override; V16 obtains its own native nine-source identities.
 start=source.index(' if ENABLE_R5:assert B(');end=source.index(' # Each decision is issued',start)
 registration=source[start:end];registration='\n'.join(line[1:] if line.startswith(' ') else line for line in registration.splitlines());registration=registration.replace("B('","B(lib,'")
 oldbind="if ENABLE_V8 and os.environ.get('ENABLE_V12')=='1':assert B(lib,'hg_aovl_v12_bind',[P,V12CB,V12POL,V12TEACH])(h,v12_cb,v12_policy,v12_teach)"
 assert registration.count(oldbind)==1
 registration=registration.replace(oldbind,"runtime=V12Runtime(lib,h,q,month,raw/f'month{month:02}.bin');v12=runtime.source")
 old20="if ENABLE_V8 and os.environ.get('ENABLE_V20')=='1':assert B(lib,'hg_aovl_v20_bind',[P,V20CB])(h,v20_cb)"
 assert registration.count(old20)==1
 from r132_native_connection import R132Runtime
 registration=registration.replace(old20,"r132=R132Runtime(lib,h,q,month)")
 old21="if ENABLE_V8 and os.environ.get('ENABLE_V21')=='1':assert B(lib,'hg_aovl_v21_bind',[P,V21CB,V21TARGET])(h,v21_cb,v21_target)"
 assert registration.count(old21)==1
 from r145_native_connection import R145Runtime
 registration=registration.replace(old21,"r145=R145Runtime(lib,h,q,month,v21,v21_cb,v21_target)")
 exec(compile(registration,str(W/'run_native.py'),'exec'))
 from ln_fusion_connection import LNRuntime,FusionConsumer,scan_reference,sha,SIDES
 ln=LNRuntime(new,h,q,month)
 print('ordinary LN and protected lifecycle configured',month,n,N,flush=True)
 candidate=run(new,h,k,n);assert not runtime.errors,runtime.errors;assert not protection.errors,protection.errors;exact_run(baseline,candidate)
 lanes,refs,receipt=ln.capture(n-1);print('native lanes',receipt,flush=True)
 consumer=FusionConsumer();hist={};jobs=[]
 for b,(a,m) in refs.items():
  if len(a):hist[b]=scan_reference(q,month,b,a,m,n-1,sha(source_tape),complete=False)
 for b,s in SIDES:
  for t,ts in [(-1,0),*[(a,z) for a,z in SIDES if a!=b]]:
   key=(b,s,t,ts);teacher=(b,s) if t<0 else (t,ts)
   if not lanes[key] or teacher[0] not in hist:continue
   jj=consumer.tree_jobs((b,s),teacher,[hist[teacher[0]]],diagnostic=True)
   jobs.append(dict(recipient=[b,s],teacher=teacher,native_records=len(lanes[key]),tree_bindings=len(jj),rows=jj[0]['rows']))
 result=dict(status='PASS_ORDINARY_LN_CONNECTION',month=month,quotes=n,closed=int(candidate[2][1]),native=receipt,reference_counts={b:len(x.refs) for b,x in hist.items()},jobs=jobs,execution_parity=True,fit_called=False,authority_changed=False)
 (W/'ln_ordinary_fusion_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)

finally:
 for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
