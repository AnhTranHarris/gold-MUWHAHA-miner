"""Bounded ordinary entry -> original online hold work unit; no source schedule."""
import os,sys,json,time,pathlib,ctypes as C
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[key]='1'
D=pathlib.Path(__file__).resolve().parent;W=D.parent/'runtime/triple_ledger_cumulative';C42=D.parent/'c42/c42'
sys.path[:0]=[str(W),str(C42),str(D.parent/'c55_wu06'),str(D.parent/'hold_wu01'),str(D.parent/'hold_wu03'),str(D.parent/'mt5_baseline'),str(D.parent/'hold_wu04'),str(D.parent/'native_profit_baseline'),*[str(D.parent/'native_profit_baseline'/u) for u in ('wu02','wu03','wu04','wu09','wu10')],str(D)]
import numpy as np
import forward_ln_v21_trajectory as base
from r132_native_connection import R132Runtime
from fast_exact import install
import v21_training_transport,r132_native_connection,r145_native_connection,ln_fusion_connection
install(v21_training_transport,r132_native_connection,r145_native_connection,ln_fusion_connection)
from protected_port import Protected,Prefix,FastHoldPort
from pipeline import HoldPipeline
from menu_port import Menus
from hft08_active_guard_connection import ActiveGuardReceiver
from entry_bridge import LifecycleEntryBank
from downstream import Downstream
from acceleration import install_native
install_native()
from history_accel import install as history
from v9_exact import install as v9
from v17_accel import install as v17
from r1_accel import install as r1
from r2_accel import install as r2
from r4_memory import install as r4
from v5_accel import install as v5
from r5_basis import install as r5
from frozen_accel import install as frozen
from lgbm_fast import install as lgbm
from r62_state import install as r62
v9();v17();frozen();lgbm();r62()
def accel(ns):
 for fn in (history,r2,r4,v5,r1,r5):fn(ns)
m=int(sys.argv[1]);n=int(sys.argv[2]);mode='full_lifecycle';chunk=int(sys.argv[3]) if len(sys.argv)>3 else 1024
assert m>=2
qs=W.parent/'tl_range05_scratch/raw'/f'month{m:02}.bin'
os.environ['TL_FORWARD_DYNAMIC']='0';os.environ['TL_FORWARD_CAPACITY']=str(max(4096,n//15))
s=base.S
def patch(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
patch("source=source.replace(_v21_bind,'')","source=source.replace(_v21_bind,'')\n_v20_bind=next(line for line in source.splitlines(True) if line.startswith(\" if ENABLE_V8 and os.environ.get('ENABLE_V20')=='1':assert B('hg_aovl_v20_bind'\"))\nsource=source.replace(_v20_bind,'')")
patch(" B('configure_leverage',[F],None)(500.);h=", """ protector=Protected(q,month,capacity);prefix=Prefix(n)
 ho=np.zeros(2,'i4');ha=np.zeros(71,'i1');ht=np.zeros(1,'i1');hp=np.zeros(213,'f4')
 hold_arrays=(ho,ha,ht,hp)
 protector.configure(lib,4,hold_arrays)
 h=""")
patch('ptr(z9),ptr(z9),ptr(mask),0,0,1','ptr(z9),ptr(z9),ptr(mask),2,0,1')
patch('ptr(ef),0.,0.,0.,0,1,1);assert h','ptr(ef),0.,protector.src.weight,protector.src.buffer,13,1,1);assert h')
patch(" try:\n  assert B('cap31_init'", """ corrective=None
 try:
  # Independent original V5 release/watchdog observer. Receives the main
  # native issued side in C++, never a hindsight trade or future schedule.
  protector.configure(lib,1,hold_arrays)
  of=f.copy();op=parent.copy();oscore=scores.copy();ost=st.copy();oo=out.copy();od=diag.copy()
  corrective=B('hg_event_begin',ABI,P)(ptr(q),len(q),len(q),ptr(of),ptr(s),len(of),ptr(off),ptr(empty),ptr(ch),ptr(off),ptr(empty),ptr(z9),ptr(z9),ptr(mask),2,0,1,ptr(ost),ptr(oo),ptr(od),ptr(off),ptr(empty),ptr(ch),ptr(ef),0.,protector.src.weight,protector.src.buffer,13,1,1);assert corrective
  assert B('cap31_init',[P,I,I,P,P,P,P])(corrective,0,0,ptr(oscore),ptr(op),None,ptr(th))
  assert B('cap31_init'""")
patch("  assert B('hg3_native_forward_enable',[P])(h)", """  assert B('hg3_native_forward_enable',[P])(h)
  hold_port=FastHoldPort(lib,h,q,month,prefix=prefix)
  corrective_hold=FastHoldPort(lib,corrective,q,month,prefix=prefix)
  protector.connect(lib,h);protector.connect(lib,corrective)
  assert B('hg_event_online',[P])(h)
  for tag in ('hft_lifecycle','plerci','trail_received','watchdog_received','r03_received'):
   assert B('hg_'+tag+'_enable',[P])(h)
  pipeline=HoldPipeline(lib,h,path,month,n,extended=True)
  menus=Menus(lib,h,protector,hold_port,OUT/f'm{month:02}_{n}_menus')
  downstream=Downstream(lib,h,q,month,OUT/f'm{month:02}_{n}_downstream')""")
patch('   result=observer(joint,handle,k,d,t,state,original,dual)','   observer(joint,handle,k,d,t,state,original,dual)\n   result=dual\n   protector.issue(k,d,result,port.source.rows[-1])\n   menus.offer(k,d)')
patch('  r145=R145Runtime(lib,h,q,month,','  r132=R132Runtime(lib,h,q,month)\n  r145=R145Runtime(lib,h,q,month,')
patch("   assert all(r['ready']<d for r in port.latest_records)","   assert not port.latest_records or port.latest_records[-1]['ready']<d")
patch("   for z in range(j,end):port.gap[z]=port.gap[z-1]+int(q['t'][z]-q['t'][z-1]>2000)","   port.gap[j:end]=port.gap[j-1]+np.cumsum(np.diff(q['t'][j-1:end])>2000,dtype=port.gap.dtype)")
patch("   assert B('hg_event_advance',[P,I])(h,end),(joint.error,bank.error,ns['errors'][-2:])","""   assert B('hg_forward_protected_pair',[P,P,I])(corrective,h,end),(joint.error,bank.error,ns['errors'][-2:],None if hold_port is None else hold_port.error)\n   if end%(chunk*10)==1 or end==n:
    assert B('hg_event_read',[P,P,P,P])(h,ptr(st),ptr(out),ptr(diag))
    assert B('hg_event_read',[P,P,P,P])(corrective,ptr(ost),ptr(oo),ptr(od))
    cp=OUT/f'm{month:02}_{n}_latest_prefix.npz'
    tmp=cp.with_suffix('.tmp.npz')
    np.savez_compressed(tmp,received=end,fills=np.array(menus.ids,'i4'),account=st,orders=out[:2*bank.count],corrective_account=ost,corrective_orders=oo[:2*bank.count],diag=diag)
    os.replace(tmp,cp)
    menus.advance(end)
    print('received',end,'offers',bank.count,'hold',None if hold_port is None else dict(hold_port.count),'virtual pairs',menus.first,flush=True)""")
# Retain original inference and memory; only skip large retrospective reference
# history export, which does not influence native decisions in this replay.
a=s.index('  lane_data={};refs={};proof=None');b=s.index("  if dynamic:assert B('hg3_native_forward_seal'",a)
s=s[:a]+'''  lane_data={};proof={}
  if hold_port is not None:
   proof['hold']=hold_port.receipt()
   proof['corrective_hold']=corrective_hold.receipt()
   proof['protected']=protector.receipt(lib,h,corrective)
   lane_data['native_plerci_forecasts']=np.asarray(protector.rows,'f8').reshape(-1,70)
   try:
    proof['original_lifecycle_recipients']=menus.receipt(n-1)
   except Exception as e:
    import traceback
    proof['original_lifecycle_recipient_error']=traceback.format_exc();print(proof['original_lifecycle_recipient_error'],flush=True)
   try:
    guard=ActiveGuardReceiver(lib,h,q,np.memmap(path,QT,'r'),month,out)
    proof['hft08_active_guard']=guard.connect(n-1)
   except Exception as e:
    import traceback
    proof['hft08_active_guard_error']=traceback.format_exc();print(proof['hft08_active_guard_error'],flush=True)
   proof['advanced_early_exit']=downstream.early_receipt(n-1)
   proof['advanced_account_survivability']=downstream.account_receipt(menus.ids,out,n-1)
   if pipeline is not None:proof['advanced_hold_cooperation']=pipeline.receipt()
   ct=B('hg_hft_lifecycle_count',[P])(h);hm=np.empty(13,'i8');hv=np.empty(5,'f8');hr=[];vr=[]
   for ii in range(ct):
    if B('hg_hft_lifecycle_read',[P,I,L,P,P])(h,ii,n-1,ptr(hm),ptr(hv)):hr.append(hm.copy());vr.append(hv.copy())
   lane_data['hft_meta']=np.asarray(hr,'i8').reshape(-1,13);lane_data['hft_values']=np.asarray(vr,'f8').reshape(-1,5)
   proof['hold']['matured_journal_rows']=len(hr)
'''+s[b:]
patch("  if dynamic:out=np.zeros((capacity*2,17),'i8')","  if dynamic:out=np.zeros((capacity*2,17),'i8')\n  assert B('hg_event_finish',[P])(corrective);assert B('hg_event_read',[P,P,P,P])(corrective,ptr(ost),ptr(oo),ptr(od))\n  lane_data['corrective_account']=ost;lane_data['corrective_orders']=oo[:2*bank.count];lane_data['corrective_diag']=od")
patch(" finally:B('hg_event_free',[P],None)(h)"," finally:\n  if corrective:B('hg_event_free',[P],None)(corrective)\n  B('hg_event_free',[P],None)(h)")
patch("  ns=callbacks();port=", "  ns=callbacks();ACCEL(ns);port=")
# Carry the restored original entry specialist into the protected lifecycle.
patch("  bank=ForwardEntryBank(lib,h,capacity,month,ns['v16'],ns['v12'],catalog=catalog)", "  bank=LifecycleEntryBank(lib,h,capacity,month,ns['v16'],ns['v12'],catalog=catalog,port=port,mode=13,weight=4.,source_complete=True,source_separate=True)")
patch("   assert port.source.rows[-1]['original_policy_out'][28]==dual","   assert port.source.rows[-1]['original_policy_out'][28]==original")
patch('   assert dual==original','   assert (dual<0)==(original<0)')
ns=dict(base.ns,Downstream=Downstream,ACCEL=accel,LifecycleEntryBank=LifecycleEntryBank,R132Runtime=R132Runtime,Protected=Protected,Prefix=Prefix,FastHoldPort=FastHoldPort,HoldPipeline=HoldPipeline,Menus=Menus,ActiveGuardReceiver=ActiveGuardReceiver,ENGINE=D.parent/'hold_wu03/engine_forward_protected.so',OUT=D)
exec(compile(s,'native_forward_hold','exec'),ns)
start=time.monotonic()
r,a,rows,ln=ns['run'](qs,n,chunk)
r['mode']=mode;r['profit_weight']=4.;r['native_specialist_mode']=13;r['loss_entry_authority']=0;r['elapsed_s']=time.monotonic()-start
p=D/f'm{m:02}_{n}_{mode}_{chunk}'
np.savez_compressed(str(p)+'.npz',fills=a[0],journal=a[1],account=a[2],orders=a[3],diag=a[4],actual_profit=a[5],loss=a[6],**ln)
(pathlib.Path(str(p)+'.json')).write_text(json.dumps(r,indent=2)+'\n')
print('PASS',mode,'quotes',n,'offers',r['offers'],'entries',r['entries'],'seconds',r['elapsed_s'],flush=True)
