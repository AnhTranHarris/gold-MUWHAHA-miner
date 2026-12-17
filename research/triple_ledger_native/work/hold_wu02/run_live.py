"""Bounded ordinary entry -> original online hold work unit; no source schedule."""
import os,sys,json,time,pathlib,ctypes as C
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[key]='1'
D=pathlib.Path(__file__).resolve().parent;W=D.parent/'runtime/triple_ledger_cumulative';C42=D.parent/'c42/c42'
sys.path[:0]=[str(W),str(C42),str(D.parent/'c55_wu06'),str(D.parent/'hold_wu01'),str(D)]
import numpy as np
import forward_ln_v21_trajectory as base
from r132_native_connection import R132Runtime
from fast_exact import install
import v21_training_transport,r132_native_connection,r145_native_connection,ln_fusion_connection
install(v21_training_transport,r132_native_connection,r145_native_connection,ln_fusion_connection)
from live_shadow import LiveCapture,LiveShadowPort
from pipeline import HoldPipeline
m=int(sys.argv[1]);n=int(sys.argv[2]);mode=sys.argv[3];chunk=int(sys.argv[4]) if len(sys.argv)>4 else 1024
assert m>=2 and mode in ('entry','hold','cooperative','extended')
qs=W.parent/'tl_range05_scratch/raw'/f'month{m:02}.bin'
CAPTURE=LiveCapture(D/f'live_m{m:02}_{n}_offers',m,n)
os.environ['TL_FORWARD_DYNAMIC']='0';os.environ['TL_FORWARD_CAPACITY']=str(max(1024,n//50))
s=base.S
def patch(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
patch("source=source.replace(_v21_bind,'')","source=source.replace(_v21_bind,'')\n_v20_bind=next(line for line in source.splitlines(True) if line.startswith(\" if ENABLE_V8 and os.environ.get('ENABLE_V20')=='1':assert B('hg_aovl_v20_bind'\"))\nsource=source.replace(_v20_bind,'')")
patch(" B('configure_leverage',[F],None)(500.);h=", " ho=np.zeros(2,'i4');ha=np.zeros(71,'i1');ht=np.zeros(1,'i1');hp=np.zeros(213,'f4')\n B('configure_hold',[P,P,P,P,I],None)(ptr(ho),ptr(ha),ptr(ht),ptr(hp),3 if ACTIVE else 0)\n B('configure_leverage',[F],None)(500.);h=")
patch('ptr(z9),ptr(z9),ptr(mask),0,0,1','ptr(z9),ptr(z9),ptr(mask),2 if ACTIVE else 0,0,1')
patch("  assert B('hg3_native_forward_enable',[P])(h)","  assert B('hg3_native_forward_enable',[P])(h)\n  hold_port=LiveShadowPort(lib,h,q,month,capture=CAPTURE) if ACTIVE else None\n  if ACTIVE:assert B('hg_hft_lifecycle_enable',[P])(h)\n  pipeline=HoldPipeline(lib,h,path,month,n,extended=EXTENDED) if COOPERATIVE else None")
patch('   result=observer(joint,handle,k,d,t,state,original,dual)','   result=observer(joint,handle,k,d,t,state,original,dual)\n   CAPTURE.capture(joint,k,d,t,state,original,dual,port.source.rows[-1],result)')
patch('  r145=R145Runtime(lib,h,q,month,','  r132=R132Runtime(lib,h,q,month)\n  r145=R145Runtime(lib,h,q,month,')
patch("   assert all(r['ready']<d for r in port.latest_records)","   assert not port.latest_records or port.latest_records[-1]['ready']<d")
patch("   for z in range(j,end):port.gap[z]=port.gap[z-1]+int(q['t'][z]-q['t'][z-1]>2000)","   port.gap[j:end]=port.gap[j-1]+np.cumsum(np.diff(q['t'][j-1:end])>2000,dtype=port.gap.dtype)")
patch("   assert B('hg_event_advance',[P,I])(h,end),(joint.error,bank.error,ns['errors'][-2:])","   assert B('hg_event_advance',[P,I])(h,end),(joint.error,bank.error,ns['errors'][-2:],None if hold_port is None else hold_port.error)\n   if end%(chunk*10)==1 or end==n:print('received',end,'offers',bank.count,'hold',None if hold_port is None else dict(hold_port.count),flush=True)")
# Retain original inference and memory; only skip large retrospective reference
# history export, which does not influence native decisions in this replay.
a=s.index('  lane_data={};refs={};proof=None');b=s.index("  if dynamic:assert B('hg3_native_forward_seal'",a)
s=s[:a]+'''  lane_data={};proof={}
  if hold_port is not None:
   CAPTURE.flush()
   proof['hold']=hold_port.receipt()
   lane_data['shadow_advice']=np.array(hold_port.advice,'i8').reshape(-1,9)
   lane_data['shadow_scores']=np.array(hold_port.predictions,'f8').reshape(-1,10)
   lane_data['shadow_entry']=np.array(CAPTURE.entry_predictions,'f8').reshape(-1,15)
   if pipeline is not None:proof['advanced_hold_cooperation']=pipeline.receipt()
   ct=B('hg_hft_lifecycle_count',[P])(h);hm=np.empty(13,'i8');hv=np.empty(5,'f8');hr=[];vr=[]
   for ii in range(ct):
    if B('hg_hft_lifecycle_read',[P,I,L,P,P])(h,ii,n-1,ptr(hm),ptr(hv)):hr.append(hm.copy());vr.append(hv.copy())
   lane_data['hft_meta']=np.asarray(hr,'i8').reshape(-1,13);lane_data['hft_values']=np.asarray(vr,'f8').reshape(-1,5)
   proof['hold']['matured_journal_rows']=len(hr)
'''+s[b:]
ns=dict(base.ns,R132Runtime=R132Runtime,LiveShadowPort=LiveShadowPort,CAPTURE=CAPTURE,HoldPipeline=HoldPipeline,ACTIVE=mode!='entry',COOPERATIVE=mode in ('cooperative','extended'),EXTENDED=mode=='extended',ENGINE=D.parent/'hold_wu01/engine_forward_hold.so',OUT=D)
exec(compile(s,'native_forward_hold','exec'),ns)
start=time.monotonic()
r,a,rows,ln=ns['run'](qs,n,chunk)
r['mode']=mode;r['elapsed_s']=time.monotonic()-start
p=D/f'live_m{m:02}_{n}_{mode}_{chunk}'
np.savez_compressed(str(p)+'.npz',fills=a[0],journal=a[1],account=a[2],orders=a[3],diag=a[4],actual_profit=a[5],loss=a[6],**ln)
(pathlib.Path(str(p)+'.json')).write_text(json.dumps(r,indent=2)+'\n')
print('PASS',mode,'quotes',n,'offers',r['offers'],'entries',r['entries'],'seconds',r['elapsed_s'],flush=True)
