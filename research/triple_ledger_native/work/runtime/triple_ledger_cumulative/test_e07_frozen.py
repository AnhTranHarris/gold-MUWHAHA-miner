"""Native source frame parity on genuine March/April quotes and archived V3 conditional schedules."""
import ctypes as C, numpy as np, zipfile,io,json,sys
from pathlib import Path
from e07_source import Frozen
from verify_e07 import source_scan
W=Path(__file__).resolve().parent;P=C.c_void_p;I=C.c_int;L=C.c_int64;F=C.c_double;ptr=lambda a:a.ctypes.data
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);lib=C.CDLL(str(W/'engine_aovl.so'));bank=Frozen();cb=bank.callback()
def B(name,args,ret=I):
 fn=getattr(lib,name);fn.argtypes=args;fn.restype=ret;return fn
ABI=[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[F,F,F,I,I,I]
res=[]
with zipfile.ZipFile(W.parent/'HybridGate_WHATIF_V3_COINEXX_CHRONOLOGICAL_REPLAY_20261129.zip') as z:
 for m in [3,4,5]:
  q=np.fromfile(W.parent/f'work_route/raw/month{m:02}.bin',QT,count=35116);n=len(q)
  v=np.load(io.BytesIO(z.read(f'compact_receipts/month{m:02}.npz')));idx=v['fill_ordinal']<n-1000;f0=v['fill_ordinal'][idx];s0=v['correct_side'][idx];assert np.array_equal(q['t'][f0],v['fill_ms'][idx]);f=np.repeat(f0,2);s=np.tile(np.array([0,1],'i1'),len(f0));off=np.zeros(len(f)+1,'i4');scores=np.zeros((len(f0),14),'f4');th=np.zeros(2,'f8');empty=np.zeros(1,'i4');ch=np.zeros(4,'i1');z9=np.zeros(13,'f4');mask=np.zeros(13,'u1');ef=np.zeros(65,'f4');st=np.array([50000,50000,50000,0,0,50000,1e20,1e20,0,0,0],'f8');out=np.zeros((len(f),17),'i8');out[:,1:5]=-1;diag=np.zeros(36,'i8')
  B('configure_leverage',[F],None)(500.);h=B('hg_event_begin',ABI,P)(ptr(q),n,n,ptr(f),ptr(s),len(f),ptr(off),ptr(empty),ptr(ch),ptr(off),ptr(empty),ptr(z9),ptr(z9),ptr(mask),0,0,0,ptr(st),ptr(out),ptr(diag),ptr(off),ptr(empty),ptr(ch),ptr(ef),0.,0.,0.,0,1,int(f0[0]));assert h
  clone=None
  try:
   assert B('cap31_init',[P,I,I,P,P,P,P])(h,0,0,ptr(scores),ptr(s0),None,ptr(th));assert B('dl41_enable',[P])(h);assert B('hg42_enable',[P])(h);assert B('hg3_enable',[P])(h);clone=B('hg_event_clone',[P],P)(h);assert clone
   assert B('hg_e07_enable',[P,type(cb)])(h,cb);assert B('hg_event_advance',[P,I])(h,n);assert B('hg_event_finish',[P])(h);assert B('hg_event_read',[P,P,P,P])(h,ptr(st),ptr(out),ptr(diag));ctrl=[a.copy() for a in (st,out,diag)];assert B('hg_event_advance',[P,I])(clone,n) and B('hg_event_finish',[P])(clone) and B('hg_event_read',[P,P,P,P])(clone,ptr(st),ptr(out),ptr(diag));assert all(np.array_equal(a,b) for a,b in zip(ctrl,(st,out,diag)))
   ids=np.flatnonzero(out[:,0]==1);fs=np.repeat(f[ids],2);ss=np.tile(np.array([0,1],'i1'),len(ids));ofs,j,expected=source_scan(W,q,fs,ss);d={(int(ids[k//2]),int(ss[k]),int(j[ii])):ii for k in range(len(fs)) for ii in range(ofs[k],ofs[k+1])};pred=np.full((len(j),8),np.nan,'f4');row_side=np.repeat(ss,np.diff(ofs))
   if m in (3,4):
    for sd in (0,1):pred[row_side==sd]=bank.predict(m,sd,expected[row_side==sd])
   meta=np.zeros(7,'i8');x=np.zeros(58,'f4');pr=np.zeros(8,'f4');count=B('hg_e07_count',[P])(h);read=B('hg_e07_frame',[P,I,L,P,P,P]);seen=set();gate=B('hg_e07_gate',[P,P,F,F,I,P]);r=np.array([.125,-.0625,.025],'f8');o=np.zeros(6,'f8');checks=0;opens=0
   for k in range(count):
    assert read(h,k,n-1,ptr(meta),ptr(x),ptr(pr));key=(int(meta[2]),int(meta[3]),int(meta[0]));assert key in d and key not in seen;seen.add(key);ii=d[key];np.testing.assert_array_equal(x,expected[ii]);assert meta[4]==m and meta[5]==int(m in (3,4));np.testing.assert_allclose(pr,pred[ii],rtol=1e-6,atol=1e-7,equal_nan=True)
    if m in (3,4):
     for zz in (pr[:4],pr[4:]):
      for risk in (0,1):
       assert gate(ptr(zz),ptr(r),1000.,500.,risk,ptr(o));gain=float(zz[0])+r[0];benefit=float(zz[1]);prob=np.clip(float(zz[2])+r[1]+r[2],0,1);tail=max(0,float(zz[3]));score=gain+benefit+(1-prob)*max(0,tail-.507);c=prob<.5 and score>0 and (benefit>0 or tail>.507);b=bool(risk and prob<.65 and tail>max(.507,5.) and score>0);np.testing.assert_allclose(o,[gain,prob,score,c,b,c or b],rtol=0,atol=1e-12);checks+=6;opens+=bool(o[-1])
    assert not read(h,k,int(meta[0])-1,ptr(meta),ptr(x),ptr(pr))
   assert len(seen)==len(d)>0
   rec=dict(month=m,quotes=n,schedule_rows=len(f0),actual_fills=len(ids),frames=count,feature_checks=count*58,prediction_checks=count*8 if m<5 else 0,unavailable_frames=count if m==5 else 0,gate_checks=checks,gate_positive=opens,account_control_identical=True,prior_read_rejections=count);res.append(rec);print(rec,flush=True)
  finally:
   B('hg_event_free',[P],None)(h)
   if clone:B('hg_event_free',[P],None)(clone)
(W/'e07_frozen_receipt.json').write_text(json.dumps(dict(status='PASS',scope='real chronological prefix of each original month; archived V3 conditional fill/side schedule, mode0 holding; no full-month strategy comparison or promotion',months=res),indent=2)+'\n')
