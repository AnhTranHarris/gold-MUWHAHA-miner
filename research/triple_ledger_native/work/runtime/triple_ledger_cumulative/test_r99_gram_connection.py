"""Authentic received-quote native evidence / qualified prior binding, no learning."""
import os,sys,pathlib,json,ctypes as C,traceback,numpy as np
W=pathlib.Path(__file__).resolve().parent
os.environ['TL_PARENT_ENGINE']=str(W.parent/'TL_RANGE05_REPAIR/engine_aovl_source_state_research.so')
p=W/'test_trail_native.py';s=p.read_text();exec(compile(s[:s.index('results=[]\nfor month')],str(p),'exec'))
sys.argv=[str(W/'run_native.py'),'v8']
os.environ['AOVL_V2_SOURCE']=str(W/'original_v2')
os.environ['V6_SOURCE_STATE_REPLAY']='0'
for key in ('V9','V10','V11','V11_EVENT','V12','V13','V14','V15','V16'):os.environ['ENABLE_'+key]='1'
original=(W/'run_native.py').read_text()
exec(compile(original[original.index('MODE=sys.argv[1]'):original.index("lib=C.CDLL(str(W/'engine_aovl.so'))")],str(W/'run_native.py'),'exec'))
config_src=(W/'test_trail_native.py').read_text(); config_src=config_src[config_src.index('def config('):config_src.index('def run(')].replace('grade,R(),RL())','grade,r1,r1label)')
exec(compile(config_src,str(W/'test_trail_native.py'),'exec'))
from r99_gram_connection import HistoricalGram,NativeRecipient
new=C.CDLL(str(W/"engine_aovl_source_state_research.so"))
from v16_source import OriginalV16,WIDTH as R99_WIDTH,POLICIES as R99_POLICIES,TARGETS as R99_TARGETS
bank=HistoricalGram(W); role_count=0; rejected=0
for mode in (0,1):
 for month in range(2,10):
  dt=int(np.datetime64(f'2026-{month:02d}-01','ms').astype('i8'))
  for role in ('actual','virtual','direct'):
   for side in (0,1):
    prior=bank.prior(mode,month,role,side,dt);assert not prior.inverse.flags.writeable and not prior.weights.flags.writeable;role_count+=1
    for wrong in (prior.training_end_ms,dt-1):
     try:bank.prior(mode,month,role,side,wrong);raise AssertionError('premature accepted')
     except ValueError:rejected+=1
  for role in ('loss','invalid'):
   try:bank.prior(mode,month,role,0,dt);raise AssertionError('invented prior')
   except ValueError:rejected+=1
u=np.load(W/'v16_archive_union_all_months.npz');report=[]
V16O=C.CFUNCTYPE(I,I,I,L,P,P);V16CB=C.CFUNCTYPE(I,I,P,P,P,P);V16POL=C.CFUNCTYPE(I,I,I,L,L,P,P,P,P);V16TEACH=C.CFUNCTYPE(I,I,I,I,P,P)
for month in [2]:
 q=np.fromfile(W.parent/'tl_range05_scratch/raw'/f'month{month:02}.bin',QT,count=35116);n=len(q);z=dict(np.load(W/'original_hft'/f'forecast_fixture_{month}.npz'));e=dict(np.load(D/f'forecast_{month}.npz'));f=z['f'][z['f']<n].copy();entry=np.load(D/f'trail_entry_{month}.npy')[:len(f)].copy();f16=u[f'f{month}'];m16=u[f'mask{month}'];p16=u[f'p{month}'];ix={int(fi)-1:i for i,fi in enumerate(f16) if 0<fi<n};v16=OriginalV16();cb_errors=[]
 @V16O
 def offer(m,d,dt,mask,p):
  try:
   if d not in ix:return 0
   i=ix[d];assert m==month and dt==q['t'][d];arr(mask,'i4',2)[:]=m16[i];arr(p,'i4',2)[:]=p16[i];return 1
  except Exception:cb_errors.append(traceback.format_exc());return -1
 @V16CB
 def static(m,x,mask,p,out):
  try:arr(out,'f8',R99_WIDTH)[:]=v16.static(m,arr(x,'f4',140),arr(mask,'i4',2),arr(p,'i4',2))[0];return 1
  except Exception:cb_errors.append(traceback.format_exc());return 0
 @V16POL
 def policy(m,d,dt,t,mask,p,x,out):
  try:arr(out,'i4',R99_POLICIES)[:]=v16.policy(m,d,dt,t,arr(mask,'i4',2),arr(p,'i4',2),arr(x,'f8',R99_WIDTH));return 1
  except Exception:cb_errors.append(traceback.format_exc());return 0
 @V16TEACH
 def teach(m,d,kind,y,out):
  try:
   a=v16.teach(m,d,kind,arr(y,'i4',5));
   if kind:arr(out,'f8',R99_TARGETS)[:]=a
   return 1
  except Exception:cb_errors.append(traceback.format_exc());return 0
 handles=[]
 try:
  h,k=config(old,month,500,500,q,f,z,e,entry,1,None);handles.append((old,h));base=run(old,h,k,n)
  h,k=config(new,month,500,500,q,f,z,e,entry,1,None);handles.append((new,h));
  if ENABLE_R5:assert B(new,'hg_aovl_r5_bind',[P,R5CB])(h,r5a_cb)
  if ENABLE_R5B:assert B(new,'hg_aovl_r5b_bind',[P,R5CB])(h,r5b_cb)
  if ENABLE_R5CDE:assert B(new,'hg_aovl_r5cde_bind',[P,R5CDECB])(h,r5cde_cb)
  if ENABLE_V4:assert B(new,'hg_aovl_v4_bind',[P,V4CB,V4PATH])(h,v4_cb,v4path_cb)
  if ENABLE_V5:assert B(new,'hg_aovl_v5_bind',[P,V5CB])(h,v5_cb)
  if ENABLE_TRANSITION:assert B(new,'hg_aovl_transition_bind',[P,TRCB])(h,tr_cb)
  if ENABLE_LOCAL:assert B(new,'hg_aovl_local_bind',[P,LCB])(h,lc_cb)
  if ENABLE_V6:assert B(new,'hg_aovl_v6_bind',[P,V6CB,F])(h,v6_cb,v6.threshold)
  if ENABLE_V6 and os.environ.get('V6_SOURCE_STATE_REPLAY')=='1':assert B(new,'hg_aovl_v6_enable_source_state_replay',[P])(h)
  if ENABLE_V7:assert B(new,'hg_aovl_v7_bind',[P,V7CB])(h,v7_cb)
  if ENABLE_V8:assert B(new,'hg_aovl_v8_bind',[P,V8CB])(h,v8_cb)
  if ENABLE_V8 and os.environ.get('ENABLE_V9')=='1':assert B(new,'hg_aovl_v9_bind',[P,V9CB,V9POL])(h,v9_cb,v9_policy)
  if ENABLE_V8 and os.environ.get('ENABLE_V10')=='1':assert B(new,'hg_aovl_v10_bind',[P,V10CB,V10POL])(h,v10_cb,v10_policy)
  if ENABLE_V8 and os.environ.get('ENABLE_V11')=='1':assert B(new,'hg_aovl_v11_bind',[P,V11CB,V11POL])(h,v11_cb,v11_policy)
  if ENABLE_V8 and os.environ.get('ENABLE_V11_EVENT')=='1':assert B(new,'hg_aovl_v11_event_bind',[P,EVCB,UNCB])(h,ev_cb,ev_union)
  if ENABLE_V8 and os.environ.get('ENABLE_V12')=='1':assert B(new,'hg_aovl_v12_bind',[P,V12CB,V12POL,V12TEACH])(h,v12_cb,v12_policy,v12_teach)
  if ENABLE_V8 and os.environ.get('ENABLE_V13')=='1':assert B(new,'hg_aovl_v13_bind',[P,V13CB,V13POL,V13TEACH])(h,v13_cb,v13_policy,v13_teach)
  if ENABLE_V8 and os.environ.get('ENABLE_V14')=='1':assert B(new,'hg_aovl_v14_bind',[P,V14CB,V14POL,V14TEACH])(h,v14_cb,v14_policy,v14_teach)
  if ENABLE_V8 and os.environ.get('ENABLE_V15')=='1':assert B(new,'hg_aovl_v15_bind',[P,V15CB,V15POL,V15TEACH])(h,v15_cb,v15_policy,v15_teach)
  if ENABLE_V8 and os.environ.get('ENABLE_V16')=='1':assert B(new,'hg_aovl_v16_bind',[P,V16O,V16CB,V16POL,V16TEACH])(h,offer,static,policy,teach)
  if ENABLE_V8 and os.environ.get('ENABLE_V17')=='1':assert B(new,'hg_aovl_v17_bind',[P,V17CB,V17POL,V17TEACH])(h,v17_cb,v17_policy,v17_teach)
  if ENABLE_V8 and os.environ.get('ENABLE_V18')=='1':assert B(new,'hg_aovl_v18_bind',[P,V18CB,V18TEACH])(h,v18_cb,v18_teach)
  if ENABLE_V8 and os.environ.get('ENABLE_V19')=='1':assert B(new,'hg_aovl_v19_bind',[P,V19CB])(h,v19_cb)
  if ENABLE_V8 and os.environ.get('ENABLE_V20')=='1':assert B(new,'hg_aovl_v20_bind',[P,V20CB])(h,v20_cb)
  if ENABLE_V8 and os.environ.get('ENABLE_V21')=='1':assert B(new,'hg_aovl_v21_bind',[P,V21CB,V21TARGET])(h,v21_cb,v21_target)
  if ENABLE_R3:assert B(new,'hg_aovl_r34_bind',[P,R,RF,EF,MF])(h,r2,r3,execution,memory_cb),errors
  elif ENABLE_R2:assert B(new,'hg_aovl_r2_bind',[P,R])(h,r2)

  result=run(new,h,k,n);assert not cb_errors and not errors,(cb_errors,errors);exact_run(base,result)
  native=NativeRecipient(new,bank);counts=np.zeros((3,2),'i8');edges=np.zeros((3,3),'i8');bindings=0;early=0;read_checks=0
  # Use all chronologically valid received cutoffs across the native prefix, not only the final window.
  for frontier in sorted(d+1 for d in v16.ids if 2000<=d+1<n)[::4]:
   for r in range(3):
    for rs in range(2):
     for teacher in [-1,*[j for j in range(3) if j!=r]]:
      for ts in ([0] if teacher<0 else [0,1]):
       prior,rows=native.lane(h,q,1,month,r,rs,teacher,ts,frontier)
       if r==2:assert prior is None
       if not rows:continue
       if teacher<0:counts[r,rs]+=len(rows)
       else:edges[teacher,r]+=len(rows)
       read_checks+=len(rows)
       if prior is not None and frontier-1 in v16.ids:
        X=np.stack([x[1] for x in rows]);Y=np.stack([x[2] for x in rows]);query=v16.rows[v16.ids[frontier-1]]['x'][140+239*rs:140+239*(rs+1)].astype('f4');args=bank.bind_update_arguments(prior,X,query,Y);assert args.arguments['prior_inverse'] is prior.inverse;bindings+=1
  print("NATIVE CHECK",len(v16.ids),len(ix),len(f),len(set(v16.ids)&set(f-1)),counts,edges,read_checks,bindings,flush=True);assert counts[:2].sum()>0 and read_checks>0
  st,o,d,*_=result;assert int(o[:,5].sum())==round(st[0]-50000)
  rec=dict(month=month,quotes=n,closed=int(d[1]),source_offers=len(ix),own_reads=counts.tolist(),cross_ledger_reads=edges.tolist(),native_window_records=read_checks,original_update_argument_bindings=bindings,loss_prior_installed=False,exact_execution_parity=True,cash_reconciled=True,fit_called=False,update_executed=False);report.append(rec);print(json.dumps(rec),flush=True)
 finally:
  for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
(W/'r99_gram_connection_receipt.json').write_text(json.dumps(dict(status='PASS_QUALIFIED_HISTORICAL_PRIOR_AND_NATIVE_BINDING',historical_roles_loaded=role_count,rejected_early_or_nonexistent_prior=rejected,scenarios=report,fit_called=False,update_executed=False,authority_changed=False),indent=2)+'\n')
