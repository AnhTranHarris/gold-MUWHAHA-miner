"""Forward entry research regression: no historical offer schedule; feed quotes as received.
Uses the inherited callbacks, original frozen router, and all three native books.
No fitting, live deployment, or hindsight direction selection.
"""
import ctypes as C, os, sys, json, hashlib
from pathlib import Path
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import numpy as np
W=Path(__file__).resolve().parent
os.environ.update(AOVL_V2_SOURCE=str(W/'original_v2'),V16_NATIVE_UNION='1',ENABLE_V11_EVENT='1')
for i in range(9,22):os.environ['ENABLE_V'+str(i)]='1'
from inherited_dual_entry.route_handoff import JointEntryPort,FRAME
from inherited_dual_entry.forward_entry import ForwardEntryBank,ForwardOperationalR99Port
from inherited_dual_entry.cooperative_entry import CooperativeEntry
from inherited_dual_entry.model_catalog import ModelCatalog
from inherited_dual_entry.triple_handoff import bind
from r99_operational_port import OperationalR99Port,OperationalR99V16
P=C.c_void_p;I=C.c_int;L=C.c_int64;F=C.c_double
ptr=lambda a:a.ctypes.data
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
ABI=[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[F,F,F,I,I,I]
PROGRAM=Path(os.environ['TL_CONSOLIDATED_ROOT'])
def callbacks():
 sys.argv=[str(W/'run_native.py'),'v8']
 ns={'__file__':str(W/'run_native.py'),'__name__':'native_forward_callbacks'}
 exec(compile((PROGRAM/'callback_bootstrap.py').read_text(),str(W/'run_native.py'),'exec'),ns)
 assert not ns['v16_index']
 ns['v16']=OperationalR99V16()
 ns['bind']=bind
 exec(compile((PROGRAM/'callback_bind.py').read_text(),'consolidated_callback_bind','exec'),ns)
 return ns

def run(path,n,chunk,*,ln_enabled=True,history=None):
 raw=np.memmap(path,QT,'r')[:n];assert len(raw)==n;replay=ChronologicalEngine(None)
 # Storage capacity and received frontier, not preloaded future quotes or offers.
 catalog=ModelCatalog.approved_archive();month=catalog.select(int(raw[0]["t"])).source_id;dynamic=os.environ.get('TL_FORWARD_DYNAMIC')=='1';q=np.zeros(n,QT);q[0]=raw[0];capacity=max(16,chunk) if dynamic else int(os.environ.get('TL_FORWARD_CAPACITY',str(max(128,n))));initial_capacity=capacity;f=np.full(2*capacity,len(q),'i4');s=np.tile(np.array([0,1],'i1'),capacity)
 off=np.zeros(len(f)+1,'i4');scores=np.zeros((capacity,14),'f4');parent=np.full(capacity,-1,'i1');th=np.zeros(2,'f8');empty=np.zeros(1,'i4');ch=np.zeros(4,'i1');z9=np.zeros(13,'f4');mask=np.zeros(13,'u1');ef=np.zeros(65,'f4');st=np.array([INITIAL,INITIAL,INITIAL,0,0,INITIAL,1e20,1e20,0,0,0],'f8');out=np.zeros((len(f),17),'i8');out[:,1:5]=-1;diag=np.zeros(36,'i8')
 lib=C.CDLL(str(ENGINE));B=lambda name,args,ret=I:bind(lib,name,args,ret)
 protector=Protected(q,month,capacity);prefix=Prefix(n)
 ho=np.zeros(2,'i4');ha=np.zeros(71,'i1');ht=np.zeros(1,'i1');hp=np.zeros(213,'f4')
 hold_arrays=(ho,ha,ht,hp)
 protector.configure(lib,4,hold_arrays)
 h=B('hg_event_begin',ABI,P)(ptr(q),len(q),len(q),ptr(f),ptr(s),len(f),ptr(off),ptr(empty),ptr(ch),ptr(off),ptr(empty),ptr(z9),ptr(z9),ptr(mask),2,0,1,ptr(st),ptr(out),ptr(diag),ptr(off),ptr(empty),ptr(ch),ptr(ef),0.,protector.src.weight,protector.src.buffer,13,1,1);assert h
 corrective=None;lane=None
 try:
  # Independent original V5 release/watchdog observer. Receives the main
  # native issued side in C++, never a hindsight trade or future schedule.
  protector.configure(lib,1,hold_arrays)
  of=f.copy();op=parent.copy();oscore=scores.copy();ost=st.copy();oo=out.copy();od=diag.copy()
  corrective=B('hg_event_begin',ABI,P)(ptr(q),len(q),len(q),ptr(of),ptr(s),len(of),ptr(off),ptr(empty),ptr(ch),ptr(off),ptr(empty),ptr(z9),ptr(z9),ptr(mask),2,0,1,ptr(ost),ptr(oo),ptr(od),ptr(off),ptr(empty),ptr(ch),ptr(ef),0.,protector.src.weight,protector.src.buffer,13,1,1);assert corrective
  assert B('cap31_init',[P,I,I,P,P,P,P])(corrective,0,0,ptr(oscore),ptr(op),None,ptr(th))
  assert B('cap31_init',[P,I,I,P,P,P,P])(h,0,0,ptr(scores),ptr(parent),None,ptr(th));assert B('dl41_enable',[P])(h);assert B('hg42_enable',[P])(h);assert B('hg3_enable',[P])(h)
  ns=callbacks();ACCEL(ns);dependency_install(ns,ENGINE);witness_config(ENGINE);port=ForwardOperationalR99Port(lib,h,q,month,[],[]);ns['v16'].r99_port=port;observer=CooperativeEntry(capacity);observer.attach(port);ns['setup'](lib,h)
  assert B('hg3_native_forward_enable',[P])(h)
  hold_port=FastHoldPort(lib,h,q,month,prefix=prefix)
  corrective_hold=FastHoldPort(lib,corrective,q,month,prefix=prefix)
  protector.connect(lib,h);protector.connect(lib,corrective)
  assert B('hg_event_online',[P])(h)
  for tag in ('hft_lifecycle','plerci','trail_received','watchdog_received','r03_received'):
   assert B('hg_'+tag+'_enable',[P])(h)
  from warm_lifecycle.received_trace import ReceivedTracePair
  from received_quote_input import ReceivedQuoteInput
  received=ReceivedTracePair(raw,month,OUT)
  from warm_lifecycle.python_owner_checkpoint import setup as setup_owners
  setup_owners(ns)
  received.bind(ns['v16'],ns['v12'])
  from warm_lifecycle.scanner_checkpoint import setup_scanners
  setup_scanners()
  from warm_lifecycle.observer_context import setup as setup_observers
  from warm_lifecycle.research_report_range import setup as setup_reports
  setup_reports(OUT)
  setup_observers(raw,OUT)
  from warm_lifecycle.cooperative_recovery import setup as setup_cooperation
  setup_cooperation(OUT)
  from warm_lifecycle.upstream_recovery import setup as setup_upstream
  setup_upstream(OUT)
  from warm_lifecycle.observer_forecasts import install as setup_forecasts
  setup_forecasts()
  from warm_lifecycle.wu44_observer_event import install as install_wu44
  install_wu44()
  pipeline=HoldPipeline(lib,h,ReceivedQuoteInput(raw,month),month,n,extended=True,received=received)
  from warm_lifecycle.wu40_resolution_batch import bind as bind_wu40
  bind_wu40(pipeline)
  menus=Menus(lib,h,protector,hold_port,OUT/f'm{month:02}_{n}_menus')
  downstream=Downstream(lib,h,q,month,OUT/f'm{month:02}_{n}_downstream')
  streaming=RollingResearch(lib,h,q,menus,downstream.early,spool_path=OUT/'research_evidence.sqlite' if os.getenv('TL_RESEARCH_SPOOL')=='1' else None);downstream.rolling_research=streaming
  bank=LifecycleEntryBank(lib,h,capacity,month,ns['v16'],ns['v12'],catalog=catalog,port=port,mode=13,weight=4.,source_complete=True,source_separate=True)
  ln=LNRuntime(lib,h,q,month) if ln_enabled else None; frames=[]; missing=[]
  r132=R132Runtime(lib,h,q,month)
  r145=R145Runtime(lib,h,q,month,ns["v21"],ns["v21_cb"],ns["v21_target"]); assert sha(path)==RECEIVED_TAPE_SHA
  if os.getenv("TL_CONSOLIDATED_SPLIT")=="1":
   from observer_lane import ObserverLane
   lane=ObserverLane(lib,h,q,raw,received,pipeline,n)
  def consume(joint,handle,k,d,t,state,original,dual):
   assert port.source.rows[-1]['d']==d
   assert B('hg3_native_source_catalog_select',[P,L])(h,t)==catalog.select(t).source_id==port.month
   assert port.source.rows[-1]['original_policy_out'][28]==original
   assert (dual<0)==(original<0)
   for sd in (0,1):port.anchor[d+1,sd]=2*k+sd
   assert not port.latest_records or port.latest_records[-1]['ready']<d
   observer(joint,handle,k,d,t,state,original,dual)
   result=dual
   received.offer(d)
   if lane is not None:lane.offer(d)
   protector.issue(k,d,result,port.source.rows[-1])
   menus.offer(k,d)
   if ln is not None:
    frame=joint.ln_source()
    if frame is None:missing.append(k)
    else:
     m,x,p=frame
     assert m[2]==d and m[3]==t and 0<=m[0]<=d and m[1]<=t and np.isfinite(x).all() and np.isfinite(p).all()
     frames.append((k,m.copy(),x.copy(),p.copy()))
   return result
  joint=JointEntryPort(lib,h,consume,full_offer_research=True)
  growth=[]
  for block in replay.native_blocks(raw,n,chunk,seed=1):
   j,end=block.start,block.end
   wu40_begin(j,end)
   if dynamic:
    oldq=q;old_arrays=bank.native_arrays();newcap=capacity;quote_cap=len(q)
    # At most one original union offer per incoming quote. Reserve only the
    # next received batch plus the existing offer population, not future ids.
    while newcap<bank.count+end-j:newcap*=2
    while quote_cap<end:quote_cap*=2
    if newcap!=capacity or quote_cap!=len(q):
     if quote_cap!=len(q):
      q=np.zeros(quote_cap,QT);q[:j]=oldq[:j]
     bank.grow_storage(newcap);observer.grow_storage(newcap)
     assert B('hg3_native_forward_grow',[P,P,I,I]+[P]*10)(h,ptr(q),len(q),newcap,*[ptr(a) for a in bank.native_arrays()],*[ptr(a) for a in bank.loss_arrays()]),(j,newcap,quote_cap)
     if q is not oldq:
      oldtimes=port._times;oldgap=port.gap;port.q=q;port._times=np.zeros(len(q),'i8');port._times[:j]=oldtimes[:j];port.gap=np.zeros(len(q),oldgap.dtype);port.gap[:j]=oldgap[:j]
     oldep,oldentry=protector.ep,protector.entry
     protector.ep=np.zeros((newcap*2,5),'f4');protector.ep[:len(oldep)]=oldep
     protector.entry=np.zeros((newcap*2,16),'f4');protector.entry[:len(oldentry)]=oldentry
     nf=np.full(newcap*2,n,'i4');nf[:len(of)]=of;of=nf
     nsides=np.tile(np.array([0,1],'i1'),newcap)
     noff=np.zeros(newcap*2+1,'i4');nps=np.full(newcap,-1,'i1');nps[:len(op)]=op;op=nps
     nscore=np.zeros((newcap,14),'f4');nscore[:len(oscore)]=oscore;oscore=nscore
     assert B('hg_bl_pair_grow',[P,P,I]+[P]*7)(corrective,h,newcap*2,ptr(of),ptr(nsides),ptr(noff),ptr(oscore),ptr(op),ptr(protector.ep),ptr(protector.entry)),(j,newcap)
     capacity=newcap;growth.append([j,len(q),capacity])
   q[j:end]=block.quotes;port._times[j:end]=q['t'][j:end]
   port.gap[j:end]=port.gap[j-1]+np.cumsum(np.diff(q['t'][j-1:end])>2000,dtype=port.gap.dtype)
   assert wu40_phase('native_pair',B('hg_forward_protected_pair',[P,P,I]),corrective,h,end),(joint.error,bank.error,ns['errors'][-2:],hold_port.error)
   if lane is not None:wu40_phase('observer_handoff',lane.advance,j,end)
   wu40_phase('chronological_commit',replay.commit_native_block,block)
   COMPONENT(lib,h,end,received,ns,corrective,protector,hold_port,corrective_hold,menus,pipeline,streaming)
   if replay.wu31_observer_boundary:
    wu40_phase('menus',menus.advance,end)
    wu40_phase('research_capture',streaming.capture,end)
   if end==n or (j-1)%max(chunk,8192)==0 or j==1:wu40_phase('trade_checkpoint',FLUSH,lib,h,end,bank.count)
  # Capture only genuinely received, matured evidence before terminal execution.
  # Capacity is not an observed quote frontier. Do not pass unused storage.
  wu40_finish(OUT)
  lane_data={};proof={}
  if dynamic:out = np.zeros((capacity*2,17),'i8')
  assert B('hg_event_read',[P,P,P,P])(h,ptr(st),ptr(out),ptr(diag))
  if hold_port is not None:
   proof['hold']=hold_port.receipt()
   proof['corrective_hold']=corrective_hold.receipt()
   proof['protected']=protector.receipt(lib,h,corrective)
   lane_data['native_plerci_forecasts']=np.asarray(protector.rows,'f8').reshape(-1,70)
   try:
    streaming.finish_spool(OUT)
    proof['native_menu_memory']=getattr(streaming,'menu_memory',None)
    proof['original_lifecycle_recipients']=streaming.lifecycle_receipt()
   except Exception as e:
    import traceback
    proof['original_lifecycle_recipient_error']=traceback.format_exc();print(proof['original_lifecycle_recipient_error'],flush=True)
   try:
    from received_strict_comparator import ReceivedStrictComparator
    guard=ActiveGuardReceiver(lib,h,q,raw,month,out,received_reference=ReceivedStrictComparator(raw,month,received.r99))
    proof['hft08_active_guard']=guard.connect(n-1)
   except Exception as e:
    import traceback
    proof['hft08_active_guard_error']=traceback.format_exc();print(proof['hft08_active_guard_error'],flush=True)
   from warm_lifecycle.export_bounded import export as bounded_export
   exported=bounded_export(OUT/'research_evidence.sqlite',OUT/'bounded_export',q,month,n-1,out,menus.ids)
   proof['advanced_early_exit']=exported['early']
   proof['advanced_account_survivability']=exported['account']
   if pipeline is not None:proof['advanced_hold_cooperation']=pipeline.receipt() if lane is None else lane.finish()
   if lane is not None:proof['independent_observer_lane']=lane.metrics
   ct=B('hg_hft_lifecycle_count',[P])(h);hm=np.empty(13,'i8');hv=np.empty(5,'f8');hr=[];vr=[]
   for ii in range(ct):
    if B('hg_hft_lifecycle_read',[P,I,L,P,P])(h,ii,n-1,ptr(hm),ptr(hv)):hr.append(hm.copy());vr.append(hv.copy())
   lane_data['hft_meta']=np.asarray(hr,'i8').reshape(-1,13);lane_data['hft_values']=np.asarray(vr,'f8').reshape(-1,5)
   proof['hold']['matured_journal_rows']=len(hr)
  if dynamic:assert B('hg3_native_forward_seal',[P])(h)
  if dynamic:out=np.zeros((capacity*2,17),'i8')
  oo=np.zeros((capacity*2,17),'i8');assert B('hg_event_finish',[P])(corrective);assert B('hg_event_read',[P,P,P,P])(corrective,ptr(ost),ptr(oo),ptr(od))
  lane_data['corrective_account']=ost;lane_data['corrective_orders']=oo[:2*bank.count];lane_data['corrective_diag']=od
  assert B('hg_event_finish',[P])(h);assert B('hg_event_read',[P,P,P,P])(h,ptr(st),ptr(out),ptr(diag))
  count=B('hg3_native_forward_count',[P])(h);assert count>0
  fills=np.array([B('hg3_native_forward_fill',[P,I])(h,k) for k in range(count)],'i4');assert np.all(np.diff(fills)>0)
  np.testing.assert_array_equal(fills,np.array([r['d']+1 for r in port.offer_history],'i4'))
  np.testing.assert_array_equal(observer.frontiers[:count,0],fills-1);assert np.all(observer.frontiers[count:,0]==-1)
  coverage=joint.coverage();assert coverage['complete'] and coverage['matched']==count
  journal=joint.journal(capacity)[:count];assert np.all(journal[:,5]==journal[:,7]);assert np.all(journal[:,6]==journal[:,7]);assert not ns['errors']
  nb=B('dl41_count',[P])(h);nr=B('hg_roll_count',[P])(h);a=np.empty((nr,23),'i8');b=np.empty_like(a);assert B('hg_roll_read',[P,P,P,I])(h,ptr(a),ptr(b),nr);np.testing.assert_array_equal(a[:,:13],b[:,:13]);assert np.isin(a[:,0],fills).all();roll=np.empty(7,'i8');assert B('hg_roll_stats',[P,P])(h,ptr(roll));assert not len(a) or np.all(a[:,1]>=q[n-1]['t']-120000);proof['rolling_native']=roll.tolist()
  assert np.all(f==n) # external schedule never modified; no known historical ids
  r=dict(quotes=n,chunk=chunk,offers=count,coverage=coverage,entries=nb,reference_checks=port.reference_checks,original_source_callbacks=port.calls,recipient_queries=port._query_count,prior_matured_records=len(port.latest_records),external_offer_rows_supplied=0,original_fallback_used=True,month=month,route_bank=bank.receipt(lib,h),fit_called=False,retrospective_direction=False,fold_transitions=port.fold_transitions,final_month=port.month,storage_growth=growth,initial_offer_capacity=initial_capacity,final_offer_capacity=capacity)
  r['ln']=dict(proof or {},available_prefill_frames=len(frames),unavailable_prefill_frames=missing,original_frozen_predictions_reference_only=True,learned_authority_changed=False)
  if frames:
   lane_data.update(prefill_offer=np.array([v[0] for v in frames],'i8'),prefill_meta=np.stack([v[1] for v in frames]),prefill_geometry=np.stack([v[2] for v in frames]),prefill_frozen_reference_only=np.stack([v[3] for v in frames]))
  return r,(fills,journal,st,out[:count*2],diag,a,b),port.offer_history,lane_data
 finally:
  if lane is not None and lane.process.is_alive():lane.abort()
  if corrective:B('hg_event_free',[P],None)(corrective)
  B('hg_event_free',[P],None)(h)
if __name__=='__main__':
 path=Path(os.environ.get('TL_FORWARD_TAPE',str(W/'quotes.bin')));n=int(os.environ.get('TL_FORWARD_QUOTES','600'))
 r,a,rows=run(path,n,1);print(json.dumps(r,indent=2),flush=True)
 if os.environ.get('TL_FORWARD_REPEAT')=='1':
  r2,b,rows2=run(path,n,37)
  for x,y in zip(a,b):np.testing.assert_array_equal(x,y)
  for x,y in zip(rows,rows2):
   for k in ('raw_mask','mask','p','x','original_policy_out','branch','pre','y'):np.testing.assert_array_equal(x[k],y[k])
  r['chunk_invariance_exact']=True
 r['tape_prefix_sha256']=hashlib.sha256(np.memmap(path,QT,'r')[:n].tobytes()).hexdigest()
 (W/f'native_catalog_entry_m{r["month"]:02}_receipt.json').write_text(json.dumps(r,indent=2)+'\n');np.savez_compressed(W/f'native_catalog_entry_m{r["month"]:02}_journal.npz',fills=a[0],journal=a[1],account=a[2],orders=a[3],diag=a[4],actual_profit=a[5],loss=a[6]);print('PASS',flush=True)
