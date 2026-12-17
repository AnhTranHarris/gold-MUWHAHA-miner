"""Forward-native LN recipient transport using protected original mechanisms.
No frozen oracle scores granted new authority; no fit or trade policy change.
Generated runner is a minimally edited original witness, not a replacement engine.
"""
import os,sys,json,hashlib,time,pathlib
D=pathlib.Path(__file__).resolve().parent; W=D.parent/'c34/full/triple_ledger_cumulative'
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
sys.path.insert(0,str(W));os.chdir(W)
import numpy as np
from ln_fusion_connection import LNRuntime,LANES,publish_native_reference
from r145_native_connection import R145Runtime
from r132_native_connection import save_recipient_history
from r132_source_connection import sha
from v21_training_transport import collect
S=(W/'test_native_forward_entry.py').read_text()
def replace(a,b):
 global S
 assert S.count(a)==1,a
 S=S.replace(a,b)
replace("lib=C.CDLL(str(W/'engine_aovl_triple_native_catalog.so'))", "lib=C.CDLL(str(ENGINE))")
replace("source=(W/'run_native.py').read_text()", "source=(W/'run_native.py').read_text()\n_v21_bind=next(line for line in source.splitlines(True) if line.startswith(\" if ENABLE_V8 and os.environ.get('ENABLE_V21')=='1':assert B('hg_aovl_v21_bind'\"))\nsource=source.replace(_v21_bind,'')")
replace('def run(path,n,chunk):','def run(path,n,chunk,*,ln_enabled=True,history=None):')
replace('  def consume(joint,handle,k,d,t,state,original,dual):','  ln=LNRuntime(lib,h,q,month) if ln_enabled else None; frames=[]; missing=[]\n  r145=R145Runtime(lib,h,q,month,ns["v21"],ns["v21_cb"],ns["v21_target"]); r145.source.raw=path.parent; assert sha(path)==r145.source.rawpins[path.name]\n  def consume(joint,handle,k,d,t,state,original,dual):')
replace('   return observer(joint,handle,k,d,t,state,original,dual)', '''   result=observer(joint,handle,k,d,t,state,original,dual)
   if ln is not None:
    frame=joint.ln_source()
    if frame is None:missing.append(k)
    else:
     m,x,p=frame
     assert m[2]==d and m[3]==t and 0<=m[0]<=d and m[1]<=t and np.isfinite(x).all() and np.isfinite(p).all()
     frames.append((k,m.copy(),x.copy(),p.copy()))
   return result''')
replace("  if dynamic:assert B('hg3_native_forward_seal',[P])(h)",'''  # Capture only genuinely received, matured evidence before terminal execution.
  # Capacity is not an observed quote frontier. Do not pass unused storage.
  lane_data={};refs={};proof=None
  if ln is not None:
   ln.q=q[:n]
   lanes,refs,proof=ln.capture(n-1)
   for key in LANES:
    rr=lanes[key];stem='lane_'+'_'.join(map(str,key))
    for j,(name,w,typ) in enumerate((('meta',18,'i8'),('geometry',1208,'f4'),('frozen_reference_only',26,'f8'))):
     lane_data[stem+'_'+name]=np.stack([a[j] for a in rr]) if rr else np.empty((0,w),typ)
   for b,(refs_b,ready) in refs.items():
    lane_data[f'book{b}_refs']=refs_b;lane_data[f'book{b}_ready']=ready
   if history is not None:
    proof['original_learning_history']=publish_native_reference(ln,n-1,path,history)
  r145.q=q[:n]
  r145_inputs=r145.capture(n-1)
  v21_path=OUT/f'm{month:02}_{n}_v21_forward_diagnostic.npz'
  save_recipient_history(v21_path,r145_inputs,'R145')
  proof['v21_native_receipt']=r145_inputs.receipt
  proof['v21_history']=str(v21_path)
  proof['v21_complete_trajectory']=collect(r145,n-1,OUT/f'm{month:02}_{n}_v21_complete_trajectory.npz')
  if n>600:
   prior_lanes,_,prior_proof=ln.capture(599)
   prior={}
   for key in LANES:
    rr=prior_lanes[key];stem='lane_'+'_'.join(map(str,key))
    for j,(name,w,typ) in enumerate((('meta',18,'i8'),('geometry',1208,'f4'),('frozen_reference_only',26,'f8'))):
     prior[stem+'_'+name]=np.stack([a[j] for a in rr]) if rr else np.empty((0,w),typ)
   np.savez_compressed(OUT/f'm{month:02}_{n}_old_frontier_599.npz',proof=json.dumps(prior_proof),**prior)
   proof['physical_old_frontier']=prior_proof
  if dynamic:assert B('hg3_native_forward_seal',[P])(h)''' )
replace('  return r,(fills,journal,st,out[:count*2],diag,a,b),port.offer_history','''  r['ln']=dict(proof or {},available_prefill_frames=len(frames),unavailable_prefill_frames=missing,original_frozen_predictions_reference_only=True,learned_authority_changed=False)
  if frames:
   lane_data.update(prefill_offer=np.array([v[0] for v in frames],'i8'),prefill_meta=np.stack([v[1] for v in frames]),prefill_geometry=np.stack([v[2] for v in frames]),prefill_frozen_reference_only=np.stack([v[3] for v in frames]))
  return r,(fills,journal,st,out[:count*2],diag,a,b),port.offer_history,lane_data''')
(D/'trajectory').mkdir(exist_ok=True); ENGINE=D/'engine_forward_ln.so';ns={'__file__':str(W/'test_native_forward_entry.py'),'__name__':'forward_ln_candidate','ENGINE':ENGINE,'LNRuntime':LNRuntime,'LANES':LANES,'publish_native_reference':publish_native_reference,'R145Runtime':R145Runtime,'save_recipient_history':save_recipient_history,'sha':sha,'collect':collect,'OUT':D/'trajectory'}
exec(compile(S,str(W/'test_native_forward_entry.py'),'exec'),ns)
run=ns['run']
if __name__=='__main__':
 m=int(sys.argv[1]); n=int(sys.argv[2]); mode=sys.argv[3];chunk=int(sys.argv[4]); path={1:D.parent/'c30/month01.bin',8:D.parent/'c33/month08.bin'}[m]; os.environ['TL_FORWARD_DYNAMIC']='1' if mode=='dynamic' else '0'; start=time.monotonic(); history=D/'trajectory'/f'm{m:02}_{n}_{mode}_ln_diagnostic.npz' if len(sys.argv)>5 and sys.argv[5]=='history' else None
 r,a,rows,ln=run(path,n,chunk,history=history);r['elapsed_s']=time.monotonic()-start;r['scope']='forward-native diagnostic; historical frozen scores reference-only; no native fit or authority change';r['source_sha256']=hashlib.file_digest(path.open('rb'),'sha256').hexdigest();
 # Separate source evidence from original economic outputs for exact parity checks.
 r['ln_evidence_arrays']={k:list(v.shape) for k,v in ln.items()};name=f'trajectory/m{m:02}_{n}_{mode}_{chunk}';np.savez_compressed(D/(name+'.npz'),fills=a[0],journal=a[1],account=a[2],orders=a[3],diag=a[4],actual_profit=a[5],loss=a[6],**ln);(D/(name+'.json')).write_text(json.dumps(r,indent=2)+'\n');print('PASS',m,n,mode,chunk,r['offers'],r['ln'],r['elapsed_s'],flush=True)
