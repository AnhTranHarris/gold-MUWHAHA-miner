"""Native independent source lane and reference target read; exact predecessor execution parity."""
import os,sys,pathlib,json,ctypes as C,numpy as np
W=pathlib.Path(__file__).resolve().parent;os.environ['TL_PARENT_ENGINE']=str(W.parent/'TL_R61_CANDIDATE/engine_aovl_source_state_research.so');os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
p=W/'test_trail_native.py';s=p.read_text();exec(compile(s[:s.index('results=[]\nfor month')],str(p),'exec'))
from range05_callbacks import Binding,population,FRAME,TARGET,REF_TARGET
from range05_target_contract import mature_targets
from range05_source import Source
M=list(map(int,sys.argv[1:])) or [2,3];result=[]
for month in M:
 q=np.fromfile(W.parent/'tl_range05_scratch/raw'/f'month{month:02}.bin',QT,count=35116);n=len(q);z=dict(np.load(W/'original_hft'/f'forecast_fixture_{month}.npz'));e=dict(np.load(D/f'forecast_{month}.npz'));f=z['f'];entry=np.load(D/f'trail_entry_{month}.npy');handles=[];binding=Binding()
 try:
  h,k=config(old,month,500,500,q,f,z,e,entry,1,None);handles.append((old,h));baseline=run(old,h,k,n)
  h,k=config(new,month,500,500,q,f,z,e,entry,1,None);handles.append((new,h));f64,pop64,s64=population(month,q)
  assert B(new,'hg_range05_full_bind_with_reference',[P,I,P,P,P,I,FRAME,TARGET,REF_TARGET])(h,month,ptr(f64),ptr(pop64),ptr(s64),len(f64),binding.frame,binding.target,binding.reference_target),binding.errors
  candidate=run(new,h,k,n);exact_run(baseline,candidate);assert not binding.errors,binding.errors
  count=B(new,'hg_range05_source_count',[P,I,I,I]);read=B(new,'hg_range05_source_read',[P,I,I,I,L,P,P,P]);target=B(new,'hg_range05_source_target',[P,I,I,I,L,P,P,P,P,P,P,P,P,P]);direct=B(new,'hg_range05_full_read',[P,I,L,P,P,P]);direct_target=B(new,'hg_range05_full_targets',[P,I,L,P,P,P]);meta=np.zeros(11,'i8');x=np.zeros(1051,'f4');v=np.zeros(57,'f8');y=np.zeros(90,'i4');mask=np.zeros(90,'u1');rq=np.zeros(30,'i4');ref=np.zeros(3,'i4');rk=np.zeros(3,'u1');rr=np.zeros(1,'i4');dm=np.zeros(7,'i8');dx=x.copy();dv=v.copy();dy=y.copy();dk=mask.copy();dr=rq.copy();t=q['t'];maturity=np.searchsorted(t,t[f64]+32000,'right');nmat=int((maturity<n).sum());ready=int((maturity<n-1).sum());early=0;inputs=np.zeros((3,2),'i8');teachers=np.zeros((3,2),'i8');valid=0;labels=0;refchecks=0;source_only=set(f64.tolist())-set(f.tolist());distinct_source_only=set();gain=0
  # Source-exact independent reference request, direction and cash checks.
  arc=np.load(W/'original_range05/HFT_RANGE05/menu'/f'decisions_{month}.npz');requests=arc['strict_request'][:len(f64)];np.testing.assert_array_equal(arc['f'][:len(f64)],f64)
  def independent_ref(i):
   fi=int(f64[i]);side=int(s64[i]);r=int(requests[i]);rt=int(t[fi]+(-r-1)) if r<0 else int(t[r]);first=int(np.searchsorted(t,rt,'right')) if r<0 else r+1;vals=[];ok=[];gap=np.r_[0,np.cumsum(np.diff(t)>2000)]
   for lat in (0,250,1000):
    j=max(first,int(np.searchsorted(t,rt+lat)));ee=min(j,n-1);vals.append(int(q['b'][ee]-q['a'][fi]-2) if side==0 else int(q['b'][fi]-q['a'][ee]-2));ok.append(j<n and gap[ee]==gap[fi] and t[ee]-t[fi]<30000)
   return np.array(vals,'i4'),np.array(ok,'u1'),r
  expect=[independent_ref(i) for i in range(ready)]
  for r in range(3):
   for rs in range(2):
    assert count(h,r,rs,0)==len(f64);assert count(h,r,rs,1)==nmat
    for i,fi in enumerate(f64):
     assert read(h,r,rs,i,n-1,ptr(meta),ptr(x),ptr(v));assert direct(h,i,n-1,ptr(dm),ptr(dx),ptr(dv));np.testing.assert_array_equal(meta[:7],dm);assert tuple(meta[7:])==(64,r,rs,i);np.testing.assert_array_equal(x,dx);np.testing.assert_array_equal(v,dv);assert not read(h,r,rs,i,int(fi)-2,ptr(meta),ptr(x),ptr(v));early+=1;inputs[r,rs]+=1
     assert read(h,r,rs,i,int(fi)-1,ptr(meta),ptr(x),ptr(v));assert meta[1]==-1 and meta[2]==-1 # fill and labels not visible at original decision
     if fi in source_only:distinct_source_only.add(int(fi))
    for i in range(nmat):
     args=(h,r,rs,i);outs=[ptr(a) for a in [meta,x,v,y,mask,rq,ref,rk,rr]];assert not target(*args,int(maturity[i]),*outs);early+=1
     if i>=ready:assert not target(*args,n-1,*outs);early+=1;continue
     assert target(*args,n-1,*outs);assert tuple(meta[7:])==(64,r,rs,i) and meta[2]==maturity[i];assert direct_target(h,i,n-1,ptr(dy),ptr(dk),ptr(dr));np.testing.assert_array_equal(y,dy);np.testing.assert_array_equal(mask,dk);np.testing.assert_array_equal(rq,dr);rv,rm,request=expect[i];np.testing.assert_array_equal(ref,rv);np.testing.assert_array_equal(rk,rm);assert rr[0]==request;refchecks+=7;teachers[r,rs]+=1
     lbl,hl,known=mature_targets(binding.source,y,mask,ref,rk)
     if known:
      valid+=1;Y=y.reshape(2,15,3).astype('f4')/100;R=ref.astype('f4')/100;delta=Y-R;worst=Y.min(2);best=int(worst.argmax());np.testing.assert_allclose(lbl[:,:,:3],delta,rtol=0,atol=0);np.testing.assert_allclose(lbl[:,:,3],delta.min(2),rtol=0,atol=0);np.testing.assert_allclose(lbl[:,:,4],np.minimum(Y,0).min(2)-np.minimum(R,0).min(),rtol=0,atol=0);np.testing.assert_array_equal(lbl[:,:,5],worst>0);np.testing.assert_array_equal(lbl[:,:,6],worst>=5);np.testing.assert_array_equal(lbl[:,:,7].ravel(),(np.arange(30)==best)&(worst.ravel()>0));np.testing.assert_allclose(lbl[:,:,8],np.maximum(worst,0));np.testing.assert_allclose(lbl[:,:,9],np.maximum(-worst,0));np.testing.assert_allclose(hl[:,0],worst.max(1),rtol=1e-6,atol=1e-6);labels+=302
     else:assert not lbl.any() and not hl.any()
  assert len(distinct_source_only)==len(source_only);assert (inputs>0).all() and (teachers>0).all();assert not read(h,3,0,0,n-1,ptr(meta),ptr(x),ptr(v));assert count(h,0,2,0)==0
  st,o,d,*_=candidate;assert int(o[:,5].sum())==round(st[0]-50000);rec=dict(month=month,quotes=n,source_anchors=len(f64),source_only=len(source_only),matured=nmat,readable=ready,closed=int(d[1]),net_cents=int(o[:,5].sum()),source_inputs=inputs.tolist(),source_targets=teachers.tolist(),mature_reference_checks=refchecks,known_target_deliveries=valid,target_coordinate_checks=labels,premature_rejections=early,exact_execution_parity=True,cash_reconciled=True,fit_called=False);result.append(rec);print(json.dumps(rec),flush=True)
 finally:
  for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
(W/('range05_source_connection_receipt_'+''.join(map(str,M))+'.json')).write_text(json.dumps(dict(status='PASS_NATIVE_INDEPENDENT_SOURCE_AND_REFERENCE',scenarios=result),indent=2)+'\n')
