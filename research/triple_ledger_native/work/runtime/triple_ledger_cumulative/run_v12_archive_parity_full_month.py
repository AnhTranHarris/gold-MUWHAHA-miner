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
 exec(compile(registration,str(W/'run_native.py'),'exec'))
 # Ordinary runtime: original lifecycle functions execute without research-only journals.
 print('protected lifecycle configured; begin native replay',month,n,N,flush=True)
 candidate=run(new,h,k,n);assert not runtime.errors,runtime.errors;assert not protection.errors,protection.errors;exact_run(baseline,candidate);st,o,d,ss,hs,gov,wd,ep=candidate
 lr=B(new,'hg_aovl_v12_lane',[P,I,I,I,I,I,L,P,P,P,P]);lt=B(new,'hg_aovl_v12_lane_targets',[P,I,I,I,I,I,L,P]);lc=B(new,'hg_aovl_lane_count',[P,I,I,I,I]);m=np.zeros(5,'i8');x=np.zeros(631,'f8');o12=np.zeros(28,'i4');y=np.zeros(15,'i4');tg=np.zeros(46,'f8');own=np.zeros((3,2),'i8');edges=np.zeros((3,3),'i8');early=targets=0
 for r in range(3):
  for rs in range(2):
   for t in [-1,*[j for j in range(3) if j!=r]]:
    for ts in ([0] if t<0 else [0,1]):
     for i in range(lc(h,r,rs,t,ts)):
      args=(h,r,rs,t,ts,i)
      if not lr(*args,n-1,ptr(m),ptr(x),ptr(o12),ptr(y)):continue
      di=int(m[0]);a=v12.rows[di];assert np.array_equal(x,a['x']);assert np.array_equal(o12,a['out'])
      assert not lr(*args,di-1,ptr(m),ptr(x),ptr(o12),ptr(y));early+=1
      if a['label'] is None or a['teacher']>=n-1:continue
      assert lt(*args,n-1,ptr(tg));np.testing.assert_allclose(tg,v12.targets(a['parent'],a['label']),rtol=0,atol=0,equal_nan=True);targets+=46
      assert not lt(*args,int(a['teacher']),ptr(tg));early+=1
      if t<0:own[r,rs]+=1
      else:edges[t,r]+=1
 # Independent book targets from strict native evidence.
 from v12_book_inputs import BookInputs
 nb=B(new,'dl41_count',[P])(h);book=np.zeros((nb,23),'i8');assert B(new,'dl41_read',[P,P,I])(h,ptr(book),nb)
 origin_index={(int(fi),int(si)):i for i,(fi,si) in enumerate(zip(f,z['s'][:N]))};assert len(origin_index)==N
 ids={origin_index[(int(a[0]),int(a[2]))]:k for k,a in enumerate(book)};assert len(ids)==nb
 binding=runtime.learners(ids);book_own=np.zeros((3,2),'i8');book_edges=np.zeros((3,3),'i8');path_checks=0;book_early=0
 for r in range(3):
  for rs in range(2):
   for t in [-1,*[j for j in range(3) if j!=r]]:
    for ts in ([0] if t<0 else [0,1]):
     for i in range(lc(h,r,rs,t,ts)):
      got=binding.read(r,rs,t,ts,i,n-1)
      if got is None:continue
      rec,teacher=got
      for packet in (rec,teacher):
       if packet is None:continue
       b,s=int(packet.evidence[4]),int(packet.evidence[5]);assert packet.basis.shape==(161,) and not packet.basis.flags.writeable
       assert packet.target.shape==((3,) if b==0 else (5,));assert packet.path_target.shape==((0,) if b==0 else (8,))
       assert packet.paired_cash.shape==((0,) if b==0 else (2,))
       assert packet.evidence[8]<n-1;assert binding.evidence(ids[int(packet.evidence[0])],b,s,int(packet.evidence[8])) is None;book_early+=1
       if b==0:assert int(packet.evidence[9])==int(book[ids[int(packet.evidence[0])],8])
       path_checks+=len(packet.target)+len(packet.path_target)
      if t<0:book_own[r,rs]+=1
      else:book_edges[t,r]+=1
 assert np.all(book_own>0) and all(book_edges[t,r]>0 for r in range(3) for t in range(3) if r!=t),(book_own,book_edges)
 # Attach independently matured inputs to original fitting and cooperation signatures.
 inputs=LearnerInputs(binding,lambda b,s,t,ts:lc(h,b,s,t,ts),n-1)
 assert set((j.book,j.side) for j in inputs.jobs)=={(b,s) for b in range(3) for s in range(2)}
 assert all(len(v)==book_own[b,s] for (b,s),v in inputs.own.items())
 counts_by_edge=np.zeros((3,3),'i8')
 for (b,s,t,ts),batch in inputs.pairs.items():
  assert len(batch.receiver_rows)==len(batch.teacher_rows)
  counts_by_edge[t,b]+=len(batch.receiver_rows)
  for receiver,teacher in zip(batch.receiver_rows,batch.teacher_rows):
   assert receiver.evidence[0]==teacher.evidence[0] and receiver.evidence[4]!=teacher.evidence[4]
 np.testing.assert_array_equal(counts_by_edge,book_edges)
 assert inputs.calibration and {h.book for h in inputs.calibration}=={1,2}
 from v12_calibration_witness import check
 calibration_bindings=check(inputs) if month==3 else []
 from v12_native_chronological import capture_native
 capture=capture_native(runtime,inputs,n-1,W/f'v12_archive_native_month{month}_{n}.npz')
 print('native independent source / book chronology',capture,flush=True)
 print('original peer/hierarchy/independent agreement fit bindings',len(calibration_bindings),flush=True)
 fit_jobs=[dict(book=j.book,side=j.side,name=j.name,rows=len(j.X),features=j.X.shape[1],target_shape=list(j.Y.shape),reg=j.reg) for j in inputs.jobs]
 histories=[dict(book=a.book,mode=a.mode,month=a.month,rows=len(a.Y),meta_width=a.Z.shape[1],provenance=a.provenance) for a in inputs.calibration]
 print('original learner fit arguments and reciprocal batches',len(fit_jobs),histories,flush=True)
 print('strict book witness',book_own.tolist(),book_edges.tolist(),path_checks,flush=True)
 print("protected test witnesses",dict(closed=int(d[1]),source_records=len(v12.rows),own=own.tolist(),edges=edges.tolist()),flush=True)
 assert np.all(own>0) and all(edges[t,r]>0 for t in range(3) for r in range(3) if t!=r),(own,edges)
 assert sum(o[:,5])==round(st[0]-50000)
 result=dict(status='PASS_V12_MANDATORY_ORDINARY_RUNTIME_LEARNER_INPUTS',month=month,quotes=n,source_records=len(v12.rows),closed=int(d[1]),own_mature_reads=own.tolist(),cross_ledger_mature_reads=edges.tolist(),target_coordinate_checks=targets,early_rejections=early,prior_reads=v12.prior_reads,strict_book_own=book_own.tolist(),strict_book_edges=book_edges.tolist(),book_target_coordinates=path_checks,original_fit_argument_jobs=fit_jobs,calibration_histories=histories,calibration_signature_bindings=calibration_bindings,no_sample_contracts=inputs.unavailable,mandatory_v12_runtime=True,book_early_rejections=book_early,original_execution_parity=True,original_account_cash_parity=True,original_holding_trailing_stats_parity=True,source_state_override=False,archived_v16_offer_injection=False,fit_called=False,authority_changed=False,scope='Protected HFT07/HFT09, PLERCI13, original trail, watchdog and R03 settings in ordinary binary; independent strict book inputs, no fitting; frozen predicted-side schedule; R66–R68 book-specific out-of-fit calibration forecasts and future live-month support not established.')
 result['chronological_capture']=capture
 (W/f'v12_archive_full_m{month}_{n}_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
finally:
 for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
