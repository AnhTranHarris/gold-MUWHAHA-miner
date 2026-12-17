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
source=(W/'run_native.py').read_text()
def callbacks():
 sys.argv=[str(W/'run_native.py'),'v8']
 ns={'__file__':str(W/'run_native.py'),'__name__':'native_forward_callbacks'}
 exec(compile(source[:source.index("lib=C.CDLL(str(W/'engine_aovl.so'))")],str(W/'run_native.py'),'exec'),ns)
 assert not ns['v16_index'] # no historical fixture in native mode
 ns['v16']=OperationalR99V16();a=source.index(" assert B('hg_aovl_bind'");b=source.index(' # Each decision is issued',a)
 ns['bind']=bind;exec(compile('def setup(lib,h):\n B=lambda name,args,ret=I:bind(lib,name,args,ret)\n'+source[a:b],'native_forward_setup','exec'),ns)
 return ns

def run(path,n,chunk):
 raw=np.memmap(path,QT,'r')[:n];assert len(raw)==n
 # Storage capacity and received frontier, not preloaded future quotes or offers.
 catalog=ModelCatalog.approved_archive();month=catalog.select(int(raw[0]["t"])).source_id;dynamic=os.environ.get('TL_FORWARD_DYNAMIC')=='1';q=np.zeros(32 if dynamic else n,QT);q[0]=raw[0];capacity=4 if dynamic else int(os.environ.get('TL_FORWARD_CAPACITY',str(max(128,n))));initial_capacity=capacity;f=np.full(2*capacity,len(q),'i4');s=np.tile(np.array([0,1],'i1'),capacity)
 off=np.zeros(len(f)+1,'i4');scores=np.zeros((capacity,14),'f4');parent=np.full(capacity,-1,'i1');th=np.zeros(2,'f8');empty=np.zeros(1,'i4');ch=np.zeros(4,'i1');z9=np.zeros(13,'f4');mask=np.zeros(13,'u1');ef=np.zeros(65,'f4');st=np.array([50000,50000,50000,0,0,50000,1e20,1e20,0,0,0],'f8');out=np.zeros((len(f),17),'i8');out[:,1:5]=-1;diag=np.zeros(36,'i8')
 lib=C.CDLL(str(W/'engine_aovl_triple_native_catalog.so'));B=lambda name,args,ret=I:bind(lib,name,args,ret)
 B('configure_leverage',[F],None)(500.);h=B('hg_event_begin',ABI,P)(ptr(q),len(q),len(q),ptr(f),ptr(s),len(f),ptr(off),ptr(empty),ptr(ch),ptr(off),ptr(empty),ptr(z9),ptr(z9),ptr(mask),0,0,1,ptr(st),ptr(out),ptr(diag),ptr(off),ptr(empty),ptr(ch),ptr(ef),0.,0.,0.,0,1,1);assert h
 try:
  assert B('cap31_init',[P,I,I,P,P,P,P])(h,0,0,ptr(scores),ptr(parent),None,ptr(th));assert B('dl41_enable',[P])(h);assert B('hg42_enable',[P])(h);assert B('hg3_enable',[P])(h)
  ns=callbacks();port=ForwardOperationalR99Port(lib,h,q,month,[],[]);ns['v16'].r99_port=port;observer=CooperativeEntry(capacity);observer.attach(port);ns['setup'](lib,h)
  assert B('hg3_native_forward_enable',[P])(h)
  bank=ForwardEntryBank(lib,h,capacity,month,ns['v16'],ns['v12'],catalog=catalog)
  def consume(joint,handle,k,d,t,state,original,dual):
   assert port.source.rows[-1]['d']==d
   assert B('hg3_native_source_catalog_select',[P,L])(h,t)==catalog.select(t).source_id==port.month
   assert port.source.rows[-1]['original_policy_out'][28]==dual
   assert dual==original
   for sd in (0,1):port.anchor[d+1,sd]=2*k+sd
   assert all(r['ready']<d for r in port.latest_records)
   return observer(joint,handle,k,d,t,state,original,dual)
  joint=JointEntryPort(lib,h,consume,full_offer_research=True)
  growth=[]
  for j in range(1,n,chunk):
   end=min(n,j+chunk)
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
     capacity=newcap;growth.append([j,len(q),capacity])
   q[j:end]=raw[j:end];port._times[j:end]=q['t'][j:end]
   for z in range(j,end):port.gap[z]=port.gap[z-1]+int(q['t'][z]-q['t'][z-1]>2000)
   assert B('hg_event_advance',[P,I])(h,end),(joint.error,bank.error,ns['errors'][-2:])
  if dynamic:assert B('hg3_native_forward_seal',[P])(h)
  if dynamic:out=np.zeros((capacity*2,17),'i8')
  assert B('hg_event_finish',[P])(h);assert B('hg_event_read',[P,P,P,P])(h,ptr(st),ptr(out),ptr(diag))
  count=B('hg3_native_forward_count',[P])(h);assert count>0
  fills=np.array([B('hg3_native_forward_fill',[P,I])(h,k) for k in range(count)],'i4');assert np.all(np.diff(fills)>0)
  np.testing.assert_array_equal(fills,np.array([r['d']+1 for r in port.offer_history],'i4'))
  np.testing.assert_array_equal(observer.frontiers[:count,0],fills-1);assert np.all(observer.frontiers[count:,0]==-1)
  coverage=joint.coverage();assert coverage['complete'] and coverage['matched']==count
  journal=joint.journal(capacity)[:count];assert np.all(journal[:,5]==journal[:,7]);assert np.all(journal[:,6]==journal[:,7]);assert not ns['errors']
  nb=B('dl41_count',[P])(h);a=np.empty((nb,23),'i8');b=np.empty_like(a);assert B('dl41_read',[P,P,I])(h,ptr(a),nb);assert B('ml_read',[P,P,I])(h,ptr(b),nb);np.testing.assert_array_equal(a[:,:13],b[:,:13]);assert np.isin(a[:,0],fills).all()
  assert np.all(f==(32 if dynamic else n)) # external schedule never modified; no known historical ids
  r=dict(quotes=n,chunk=chunk,offers=count,coverage=coverage,entries=nb,reference_checks=port.reference_checks,original_source_callbacks=port.calls,recipient_queries=port._query_count,prior_matured_records=len(port.latest_records),external_offer_rows_supplied=0,original_fallback_used=True,month=month,route_bank=bank.receipt(lib,h),fit_called=False,retrospective_direction=False,fold_transitions=port.fold_transitions,final_month=port.month,storage_growth=growth,initial_offer_capacity=initial_capacity,final_offer_capacity=capacity)
  return r,(fills,journal,st,out[:count*2],diag,a,b),port.offer_history
 finally:B('hg_event_free',[P],None)(h)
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
