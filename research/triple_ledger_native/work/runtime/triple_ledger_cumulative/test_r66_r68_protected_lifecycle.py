"""Run recovered V12 historical callbacks alongside the protected V5 lifecycle.
Frozen predicted-side schedule, not retrospective side oracle. Research binary
only to enable journals: V6 source-state replay and archived V16 offer injection
are NOT enabled. No new fitting or order authority. The ordinary protected
execution policy is compared to the same execution path without extra evidence.
"""
import os,sys,pathlib,json
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
W=pathlib.Path(__file__).resolve().parent
month=int(sys.argv[1]) if len(sys.argv)>1 else 3
nq=int(sys.argv[2]) if len(sys.argv)>2 else 7000
raw=W.parent/'tl_range05_scratch/raw'
os.environ['AOVL_V2_SOURCE']=str(W/'original_v2')
os.environ.pop('V6_SOURCE_STATE_REPLAY',None);os.environ['V16_NATIVE_UNION']='1'
for key in ('V9','V10','V11','V11_EVENT','V12','V13','V14','V15','V16','V17','V18','V19','V20','V21'):os.environ['ENABLE_'+key]='1'
sys.argv=[str(W/'run_native.py'),'v8']
source=(W/'run_native.py').read_text();exec(compile(source[:source.index("lib=C.CDLL(str(W/'engine_aovl.so'))")],str(W/'run_native.py'),'exec'))
from r66_r68_connection import HistoricalV12
from v16_frozen_domain import FrozenV16Domain
v16=FrozenV16Domain()
# Reuse the inherited V5 config/settlement routines exactly, with a separate
# extended evidence binding instead of the base V1-only binding for candidate.
D=W/'original_plerci';s=(W/'test_trail_native.py').read_text();a=s.index('from original_plerci.native_trail_bridge import DT');b=s.index('def validate(');helper=s[a:b]
helper=helper.replace("new=C.CDLL(str(W/'engine_aovl.so'))","new=C.CDLL(str(W/'engine_aovl_source_state_research.so'))")
helper=helper.replace("str(W.parent/'TL_PLERCI_CANDIDATE/engine_aovl_source_state_research.so')","str(W.parent/'TL_R66_R68_CANDIDATE/engine_aovl_source_state_research.so')")
helper=helper.replace('def config(lib,month,capital,lev,q,f,z,e,entry,mode,shadow):','def config(lib,month,capital,lev,q,f,z,e,entry,mode,shadow,extended=False):')
helper=helper.replace('(h,history,oracle,grade,R(),RL());','(h,history,oracle,grade,r1 if extended else R(),r1label if extended else RL());')
exec(compile(helper,str(W/'test_trail_native.py'),'exec'))
q=np.fromfile(raw/f'month{month:02}.bin',QT,count=nq);n=len(q);v12=HistoricalV12(raw/f'month{month:02}.bin',month);v12.verify_prefix(q)
z=dict(np.load(W/'original_hft'/f'forecast_fixture_{month}.npz'));e=dict(np.load(D/f'forecast_{month}.npz'));N=int(np.searchsorted(z['f'],n-1,side='left'));N-=N%2;assert N>0
z['f']=z['f'][:N];z['s']=z['s'][:N];z['chosen']=z['chosen'][:N//2];f=z['f'];entry=np.load(D/f'trail_entry_{month}.npy')[:N];assert len(entry)==N
handles=[]
try:
 h,k=config(old,month,500,500,q,f,z,e,entry,1,None);handles.append((old,h));obs=run(old,h,k,n);shadow=np.ascontiguousarray(obs[-1][np.argsort(obs[-1]['i'].astype('i8')*36+obs[-1]['group'],kind='stable')]);mode=4 if len(shadow) else 1;shadow=shadow if mode==4 else None
 h,k=config(old,month,500,500,q,f,z,e,entry,mode,shadow);handles.append((old,h));baseline=run(old,h,k,n)
 h,k=config(new,month,500,500,q,f,z,e,entry,mode,shadow,True);handles.append((new,h));lib=new
 # Bind each inherited V1–V21 callback in its original order. No research
 # source-state override; V16 obtains its own native nine-source identities.
 start=source.index(' if ENABLE_R5:assert B(');end=source.index(' # Each decision is issued',start)
 registration=source[start:end];registration='\n'.join(line[1:] if line.startswith(' ') else line for line in registration.splitlines());registration=registration.replace("B('","B(lib,'")
 exec(compile(registration,str(W/'run_native.py'),'exec'))
 for name in ('trail','watchdog','r03'):assert B(new,f'hg_{name}_received_enable',[P])(h)
 print('protected lifecycle configured; begin native replay',month,n,N,flush=True)
 candidate=run(new,h,k,n);exact_run(baseline,candidate);st,o,d,ss,hs,gov,wd,ep=candidate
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
 print("protected test witnesses",dict(closed=int(d[1]),source_records=len(v12.rows),own=own.tolist(),edges=edges.tolist()),flush=True)
 assert np.all(own>0) and all(edges[t,r]>0 for t in range(3) for r in range(3) if t!=r),(own,edges)
 assert sum(o[:,5])==round(st[0]-50000)
 result=dict(status='PASS_V12_WITH_PROTECTED_LIFECYCLE_RESEARCH_BINARY',month=month,quotes=n,source_records=len(v12.rows),closed=int(d[1]),own_mature_reads=own.tolist(),cross_ledger_mature_reads=edges.tolist(),target_coordinate_checks=targets,early_rejections=early,prior_reads=v12.prior_reads,original_execution_parity=True,original_account_cash_parity=True,original_holding_trailing_stats_parity=True,source_state_override=False,archived_v16_offer_injection=False,fit_called=False,authority_changed=False,scope='Protected HFT07/HFT09, PLERCI13, original trail, watchdog and R03 settings in cumulative research binary; frozen predicted-side schedule, not conditional WHATIF; later-month full assembled replay, full native learned authority, and ordinary binary journal activation not qualified.')
 (W/f'r66_r68_protected_lifecycle_m{month}_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
finally:
 for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
