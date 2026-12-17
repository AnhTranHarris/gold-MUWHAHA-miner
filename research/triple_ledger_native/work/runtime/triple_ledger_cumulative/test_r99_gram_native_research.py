"""Original research-mode native replay; separate from protected operational replay.
Use exact archived source schedule, no new model fits, order authority or prior update.
"""
import os, sys
from pathlib import Path
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
W=Path(__file__).resolve().parent
os.environ['AOVL_V2_SOURCE']=str(W/'original_v2')
os.environ['V6_SOURCE_STATE_REPLAY']='1'
os.environ['V16_NATIVE_UNION']='0'
for key in ('V9','V10','V11','V11_EVENT','V12','V13','V14','V15','V16'):os.environ['ENABLE_'+key]='1'
raw=Path(sys.argv[1]) if len(sys.argv)>1 else W.parent/'tl_range05_scratch/raw'
sys.argv=[str(W/'run_native.py'),'v8']
s=(W/'run_native.py').read_text()
a=s.index("lib=C.CDLL(str(W/'engine_aovl.so'))")
exec(compile(s[:a],str(W/'run_native.py'),'exec'))
from r99_gram_connection import HistoricalGram,NativeRecipient
lib=C.CDLL(str(W/'engine_aovl_source_state_research.so'))
def B(name,args,ret=I):
 f=getattr(lib,name);f.argtypes=args;f.restype=ret;return f
month=2;mode=1
q=np.fromfile(raw/f'month{month:02}.bin',QT,count=7000);n=len(q)
U=np.load(W/'v16_archive_union_all_months.npz');f_all=U[f'f{month}'];mask_all=U[f'mask{month}'];parent_all=U[f'p{month}'];idx={int(fi)-1:i for i,fi in enumerate(f_all) if 0<fi<n}
@V16O
def v16_offer(m,d,dt,mask,p):
 try:
  if d not in idx:return 0
  i=idx[d];assert m==month and dt==q['t'][d];arr(mask,'i4',2)[:]=mask_all[i];arr(p,'i4',2)[:]=parent_all[i];return 1
 except Exception:errors.append(traceback.format_exc());return -1
valid=(f_all>0)&(f_all<n)&(parent_all[:,mode]>=0);f0=np.ascontiguousarray(f_all[valid],'i4');s0=np.ascontiguousarray(parent_all[valid,mode],'i1');assert len(f0)>0
f=np.repeat(f0,2);sides=np.tile(np.array([0,1],'i1'),len(f0));off=np.zeros(len(f)+1,'i4');scores=np.zeros((len(f0),14),'f4');th=np.zeros(2,'f8');empty=np.zeros(1,'i4');ch=np.zeros(4,'i1');z9=np.zeros(13,'f4');mask=np.zeros(13,'u1');ef=np.zeros(65,'f4');st=np.array([50000,50000,50000,0,0,50000,1e20,1e20,0,0,0],'f8');out=np.zeros((len(f),17),'i8');out[:,1:5]=-1;diag=np.zeros(36,'i8');ABI=[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[F,F,F,I,I,I]
B('configure_leverage',[F],None)(500.);h=B('hg_event_begin',ABI,P)(ptr(q),n,n,ptr(f),ptr(sides),len(f),ptr(off),ptr(empty),ptr(ch),ptr(off),ptr(empty),ptr(z9),ptr(z9),ptr(mask),0,0,1,ptr(st),ptr(out),ptr(diag),ptr(off),ptr(empty),ptr(ch),ptr(ef),0.,0.,0.,0,1,int(f0[0]));assert h
advance=B('hg_event_advance',[P,I]);read_state=B('hg_event_read',[P,P,P,P]);finish=B('hg_event_finish',[P]);free=B('hg_event_free',[P],None);clone=0
# Execute precisely the inherited callback registration and control-clone parity sequence.
source=(W/'run_native.py').read_text();start=source.index('try:\n assert B(\'cap31_init\'');end=source.index(' nb=book_count(h);',start)
body=source[start+len('try:\n'):end];body='\n'.join(line[1:] if line.startswith(' ') else line for line in body.splitlines());
try:
 exec(compile(body,str(W/'run_native.py'),'exec'))
 bank=HistoricalGram(W);native=NativeRecipient(lib,bank);own=np.zeros((3,2),'i8');edges=np.zeros((3,3),'i8');bindings=np.zeros((2,2),'i8');records=0;query_checks=0
 # All records must be mature before actual current source-query frontier.
 for d in sorted(v16.ids):
  frontier=d+1
  if frontier>=n:continue
  for r in range(3):
   for rs in range(2):
    for teacher in [-1,*[j for j in range(3) if j!=r]]:
     for ts in ([0] if teacher<0 else [0,1]):
      prior,rows=native.lane(h,q,mode,month,r,rs,teacher,ts,frontier)
      if r==2:assert prior is None
      if not rows:continue
      records+=len(rows)
      if teacher<0:own[r,rs]+=len(rows)
      else:edges[teacher,r]+=len(rows)
      if prior is not None:
       X=np.stack([row[1] for row in rows]);Y=np.stack([row[2] for row in rows]);x=v16.rows[v16.ids[d]]['x'][140+239*rs:140+239*(rs+1)].astype('f4');args=bank.bind_update_arguments(prior,X,x,Y);assert args.arguments['prior_inverse'] is prior.inverse;assert args.arguments['W'] is prior.weights;bindings[r,rs]+=1;query_checks+=239
 assert np.all(own>0) and np.all(bindings>0) and all(edges[t,r]>0 for t in range(3) for r in range(3) if t!=r),(own,edges,bindings,len(v16.ids))
 result=dict(status='PASS_NATIVE_RESEARCH_MODE_PRIOR_BINDING',quotes=n,source_offers=len(idx),selected_source_schedule=len(f0),own_reads=own.tolist(),cross_ledger_reads=edges.tolist(),original_residual_signature_bindings=bindings.tolist(),query_coordinate_checks=query_checks,native_window_records=records,actual_control_receipt_parity=True,fit_called=False,residual_executed=False,authority_changed=False,protected_operational_mode_qualified=False)
 (W/'r99_gram_native_research_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
finally:
 free(h)
 if clone:free(clone)
