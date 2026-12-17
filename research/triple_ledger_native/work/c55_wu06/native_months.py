"""Cycle 55 redo: actual inherited forward entry execution, additive dollar/time
teacher attached to the original matured R99 publication. No change to native
entry selection, original specialists, downstream, or authority.
A full completed month is required before this stream is eligible for fitting.
"""
import os,sys,hashlib,time,json,pathlib,ctypes as C,signal
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[key]='1'
D=pathlib.Path(__file__).resolve().parent
PARENT=pathlib.Path(os.getenv('TL_ROOT','/mnt/data/tl_stage4_work'))
W=PARENT/'c34/full/triple_ledger_cumulative';C42=PARENT/'c42'
sys.path[:0]=[str(W),str(C42)]
import numpy as np
import forward_ln_v21_trajectory as base
from r132_native_connection import R132Runtime
from itertools import product
from shard import Shards, atomic_json
from fast_exact import install
import v21_training_transport, r132_native_connection, r145_native_connection, ln_fusion_connection
if os.getenv("TL_FAST_EXACT")=="1":install(v21_training_transport,r132_native_connection,r145_native_connection,ln_fusion_connection)
m=int(sys.argv[1]);prefix=int(sys.argv[2]) if len(sys.argv)>2 else None;out=D/((f'm{m:02}' if prefix is None else f'm{m:02}_prefix{prefix}')+('_fast' if os.getenv('TL_FAST_EXACT')=='1' else ''));out.mkdir(exist_ok=True)
qs=W.parent/'tl_range05_scratch/raw'/f'month{m:02}.bin'
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
n=qs.stat().st_size//QT.itemsize
assert n=={1:7699274,2:7102818,3:8859103,4:7831685,5:8011360,6:9347508,7:8075197}[m]
os.environ['TL_FORWARD_DYNAMIC']='1'
STOP=[False]
START=time.monotonic()
BUDGET=float(os.getenv('TL_WU_SECONDS','0'))
def stop(_sig,_frame):STOP[0]=True
signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
source_pin=hashlib.file_digest(qs.open('rb'),'sha256').hexdigest()
assert source_pin=={1:'d18913515b1465068e73bbb46d16d6e36b0bb36bc69d19dc1290d827ed214c12',2:'252c51d3190a8874fc0647ad31e3b95d7cd70df56e94003854242afe5ee49729',3:'f7c3430784fc2de0a3a3a424f8b356bdc5e2e7db7c49bd375f508f55d4a0786a',4:'ab76bec19e51fd8fefbaec4487cc43c84068738e56a5de1e6b4c0531d3ea77fe',5:'5953be9df2f25b7f529f79ddc6599008be8e6125387b5e108df3fef8bc0f0b92',6:'40e20e6e4b16f69ae897c33c428aa085a8a925ae86d16fd675623fbbd2228bdd',7:'2dead821ea2cca9089715c36bc6b06e8fe4fa3eefd7f13b1a0535ae5f5574bc8'}[m]
shards=Shards(out/'offers',dict(month=m,tape_sha256=source_pin,runner='C55 WU05' if m==5 else 'C55 WU06',full_population=prefix is None))
# Observer of original matured native R99 rows, not new independent offers.
# All six directional books retain their separate identities; the native
# portfolio receives no synthetic outcomes. Virtual extrema remain virtual.
rec_dtype=np.dtype([('tid','<i8'),('book','<i1'),('side','<i1'),('fill','<i8'),('exit','<i8'),('ready','<i8'),('cash','<i8'),('elapsed_ms','<i8'),('observed','<i8')])
class TargetTeacher:
 def __init__(self):
  self.cursor=0; self.rows=0; self.last_tick=0
  self.previous_count=0
  self.old=(out/'matured_dollar_time.bin').open('rb') if (out/'matured_dollar_time.bin').exists() else None
  self.old_rows=(out/'matured_dollar_time.bin').stat().st_size//rec_dtype.itemsize if self.old else 0
  self.sink=open(out/'matured_dollar_time.bin.pending','wb')
  self.count=np.zeros((3,2),np.int64)
 def receive(self,port,d):
  records=port.latest_records
  if len(records)<self.cursor:raise RuntimeError('matured native teacher went backwards')
  new=records[self.cursor:]
  a=np.empty(len(new),rec_dtype)
  for i,r in enumerate(new):
   tid,b,s=map(int,r['identity']);f,e,ready,cash=map(int,(r['fill'],r['exit'],r['ready'],r['cash']))
   if not 0<=f<e<ready<d:raise RuntimeError('non-causal native target')
   a[i]=(tid,b,s,f,e,ready,cash,int(port.q['t'][e])-int(port.q['t'][f]),d)
   self.count[b,s]+=1
  if self.old and self.rows<self.old_rows:
   k=min(len(a),self.old_rows-self.rows);assert self.old.read(k*rec_dtype.itemsize)==a[:k].tobytes(),'committed native teacher evidence differs on replay'
  a.tofile(self.sink);self.cursor=len(records);self.rows+=len(a)
 def progress(self,j,offers):
  self.last_tick=j
  self.sink.flush();os.fsync(self.sink.fileno())
  obj=dict(phase='chronological entry acquisition',month=m,received_quotes=j,required_quotes=n,native_offers=offers,matured_dollar_time_records=self.rows,book_side_counts=self.count.tolist(),eligible_for_training=False,committed_offer_shards=len(shards.manifest['shards']),committed_offer_rows=sum(x['count'] for x in shards.manifest['shards']))
  if self.rows>=self.old_rows and shards.i>=len(shards.manifest['shards']):atomic_json(out/'progress.json',obj)
  if STOP[0] or (BUDGET>0 and time.monotonic()-START>=BUDGET):raise InterruptedError('requested work-unit boundary')
  print(json.dumps(obj),flush=True)
teacher=TargetTeacher()
s=base.S
def patch(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError('parent source changed: '+a[:80])
 s=s.replace(a,b)
# C42 already retains LN/V21 and original R99. Install the existing original
# R132 consumer directly, as the original ordinary native runner does.
patch("source=source.replace(_v21_bind,'')","source=source.replace(_v21_bind,'')\n_v20_bind=next(line for line in source.splitlines(True) if line.startswith(\" if ENABLE_V8 and os.environ.get('ENABLE_V20')=='1':assert B('hg_aovl_v20_bind'\"))\nsource=source.replace(_v20_bind,'')")
patch('  r145=R145Runtime(lib,h,q,month,','  r132=R132Runtime(lib,h,q,month)\n  r145=R145Runtime(lib,h,q,month,')
patch('   result=observer(joint,handle,k,d,t,state,original,dual)','   result=observer(joint,handle,k,d,t,state,original,dual)\n   TEACHER.receive(port,d)\n   SHARDS.capture(joint,k,d,t,state,original,dual,port.source.rows[-1],result)')
patch("   assert all(r['ready']<d for r in port.latest_records)","   assert not port.latest_records or port.latest_records[-1]['ready']<d")
patch("   for z in range(j,end):port.gap[z]=port.gap[z-1]+int(q['t'][z]-q['t'][z-1]>2000)","   port.gap[j:end]=port.gap[j-1]+np.cumsum(np.diff(q['t'][j-1:end])>2000,dtype=port.gap.dtype)")
patch("   assert B('hg_event_advance',[P,I])(h,end),(joint.error,bank.error,ns['errors'][-2:])","   assert B('hg_event_advance',[P,I])(h,end),(joint.error,bank.error,ns['errors'][-2:])\n   TEACHER.progress(end,bank.count)")
# Preserve original history generation. Avoid obsolete C42 old-frontier
# diagnostics during actual training data acquisition.
a=s.index('  if n>600:\n   prior_lanes');b=s.index("  if dynamic:assert B('hg3_native_forward_seal'",a)
s=s[:a]+'''  r132.q=q[:n]
  h132=r132.capture(n-1)
  save_recipient_history(OUT/f'm{month:02}_r132_native.npz',h132,'R132')
  proof['r132_native_receipt']=h132.receipt
'''+s[b:]
ns=dict(base.ns,R132Runtime=R132Runtime,TEACHER=teacher,SHARDS=shards,OUT=out)
exec(compile(s,'cycle55_native_entry','exec'),ns)
teacher.progress(0,0)
try:
 r,a,rows,ln=ns['run'](qs,prefix or n,1024,history=out/'ln_native_history.npz')
 shards.flush()
 teacher.progress(prefix or n,shards.count)
 # No fitting on incomplete month or fabricated actual counterfactual.
 np.savez_compressed(out/'native_journal.npz',fills=a[0],journal=a[1],account=a[2],orders=a[3],diag=a[4],actual_profit=a[5],loss=a[6],**ln)
 r.update(scope='entry only, original parent, additive maturity teacher',complete_month=prefix is None,fit_called=False,authority_changed=False,source_sha256=hashlib.file_digest(qs.open('rb'),'sha256').hexdigest(),matured_target_records=teacher.rows,book_side_counts=teacher.count.tolist())
 (out/'complete.json').write_text(json.dumps(r,indent=2)+'\n')
except InterruptedError:
 # A deliberate stop is honored only between original native advance calls.
 if shards.i>=len(shards.manifest['shards']):shards.flush()
 STOP[0]=False;BUDGET=0
 if teacher.rows>=teacher.old_rows and shards.i>=len(shards.manifest['shards']):
  teacher.progress(teacher.last_tick,shards.count)
finally:
 teacher.sink.close()
 if teacher.old:teacher.old.close()
 if teacher.rows>=teacher.old_rows and shards.i>=len(shards.manifest['shards']):os.replace(out/'matured_dollar_time.bin.pending',out/'matured_dollar_time.bin')
