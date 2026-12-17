"""Exact original stream policy parity; isolated research mode0 holding and original V3 conditional schedule."""
import ctypes as C,numpy as np,zipfile,io,json,os
from pathlib import Path
from e07_source import Frozen
from verify_e07 import source_scan
W=Path(__file__).resolve().parent;P=C.c_void_p;I=C.c_int;L=C.c_int64;F=C.c_double;ptr=lambda a:a.ctypes.data
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);lib=C.CDLL(str(W/'engine_aovl.so'));old=C.CDLL(str(W/'e07_original_policy.so'));bank=Frozen();cache={}
@C.CFUNCTYPE(I,I,I,P,P)
def cb(m,s,x,out):
 xx=np.ctypeslib.as_array((C.c_float*58).from_address(x));yy=np.ctypeslib.as_array((C.c_float*8).from_address(out));key=(m,s,xx.tobytes());value=cache.get(key);yy[:]=bank.predict(m,s,xx)[0] if value is None else value;return 1
def B(name,args,ret=I):
 fn=getattr(lib,name);fn.argtypes=args;fn.restype=ret;return fn
ABI=[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[F,F,F,I,I,I]
old.stream.argtypes=[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*5+[I,I,I];old.stream.restype=None
init=lambda:np.array([50000,50000,50000,0,0,50000,1e20,1e20,0,0,0],'f8')
res=[]
with zipfile.ZipFile(W.parent/'HybridGate_WHATIF_V3_COINEXX_CHRONOLOGICAL_REPLAY_20261129.zip') as z:
 for m,target in [(3,518651),(3,614317),(3,628333),(4,378536)]:
  q=np.fromfile(W.parent/f'work_route/raw/month{m:02}.bin',QT,count=target+4000);n=len(q);v=np.load(io.BytesIO(z.read(f'compact_receipts/month{m:02}.npz')));idx=(v['fill_ordinal']>=np.searchsorted(q['t'],q['t'][target]-240000))&(v['fill_ordinal']<n-1000);f0=v['fill_ordinal'][idx];s0=v['correct_side'][idx];assert np.array_equal(q['t'][f0],v['fill_ms'][idx]);f=np.repeat(f0,2);s=np.tile(np.array([0,1],'i1'),len(f0));off=np.zeros(len(f)+1,'i4');scores=np.zeros((len(f0),14),'f4');th=np.zeros(2,'f8');empty=np.zeros(1,'i4');ch=np.zeros(4,'i1');z9=np.zeros(13,'f4');mask=np.zeros(13,'u1');ef=np.zeros(65,'f4');off0=np.zeros(len(f0)+1,'i4')
  ofs,j,xx=source_scan(W,q,f0,s0);row_side=np.repeat(s0,np.diff(ofs));pr=np.zeros((len(j),8),'f4');g=np.zeros(len(j),'u1')
  for sd in (0,1):pr[row_side==sd]=bank.predict(m,sd,xx[row_side==sd])
  # Exact feature-key cache of frozen inference only; the native observer still receives each causal prefix.
  ff=np.repeat(f0,2);ss=np.tile(np.array([0,1],'i1'),len(f0));oo0,jj,features=source_scan(W,q,ff,ss);sides=np.repeat(ss,np.diff(oo0))
  for sd in (0,1):
   xs=features[sides==sd];ys=bank.predict(m,sd,xs);cache.update({(m,sd,x.tobytes()):y for x,y in zip(xs,ys)})
  for mode in (10,):
   k=0 if mode==8 else 4;p=np.ascontiguousarray(pr[:,k:k+3]);tail=np.ascontiguousarray(np.column_stack([pr[:,k+3],pr[:,k+3],1-pr[:,k+2]]),'f4');a=init();oo=np.zeros((len(f0),16),'i8');oo[:,1:5]=-1;dd=np.zeros(26,'i8');old.stream(ptr(q),n,n,ptr(f0),ptr(s0),len(f0),ptr(off0),ptr(empty),ptr(ch),ptr(off0),ptr(empty),ptr(z9),ptr(z9),ptr(mask),0,0,0,ptr(a),ptr(oo),ptr(dd),ptr(ofs),ptr(j),ptr(g),ptr(p),ptr(tail),mode,1,int(f0[0]))
   st=init();out=np.zeros((len(f),17),'i8');out[:,1:5]=-1;diag=np.zeros(36,'i8');B('configure_leverage',[F],None)(50.);h=B('hg_event_begin',ABI,P)(ptr(q),n,n,ptr(f),ptr(s),len(f),ptr(off),ptr(empty),ptr(ch),ptr(off),ptr(empty),ptr(z9),ptr(z9),ptr(mask),0,0,0,ptr(st),ptr(out),ptr(diag),ptr(off),ptr(empty),ptr(ch),ptr(ef),0.,0.,0.,0,1,int(f0[0]));assert h
   try:
    assert B('cap31_init',[P,I,I,P,P,P,P])(h,0,0,ptr(scores),ptr(s0),None,ptr(th));assert B('dl41_enable',[P])(h);assert B('hg42_enable',[P])(h);assert B('hg3_enable',[P])(h);assert B('hg_e07_enable',[P,type(cb)])(h,cb);assert B('hg_e07_enable_research_policy',[P,I])(h,mode)
    assert B('hg_event_advance',[P,I])(h,n);assert B('hg_event_finish',[P])(h);assert B('hg_event_read',[P,P,P,P])(h,ptr(st),ptr(out),ptr(diag));sel=out[2*np.arange(len(f0))+s0,:16];bad=np.flatnonzero(np.any(sel!=oo,axis=1));print('receipt diffs',m,mode,len(bad), 'first', [(int(i),sel[i].tolist(),oo[i].tolist()) for i in bad[:2]],flush=True);np.testing.assert_array_equal(sel,oo);np.testing.assert_allclose(st,a,rtol=1e-12,atol=1e-10)
    counts=np.zeros(3,'i8');assert B('hg_e07_policy_counts',[P,P])(h,ptr(counts));np.testing.assert_array_equal(counts,dd[23:26]);nr=B('hg_e07_policy_count',[P])(h);meta=np.zeros(5,'i8');vals=np.zeros(9,'f8');read=B('hg_e07_policy_read',[P,I,L,P,P]);nonzero=0;pos=0
    for i in range(nr):
     assert read(h,i,n-1,ptr(meta),ptr(vals));nonzero+=bool(np.any(vals[:3]!=0));pos+=bool(vals[8]);assert not read(h,i,int(meta[0])-1,ptr(meta),ptr(vals))
    rec=dict(month=m,target=target,mode=mode,quote_count=n-int(f0[0]),scheduled=len(f0),actual_fills=int((sel[:,0]==1).sum()),exact_receipt_coords=sel.size,policy_rows=nr,hold_exit_feedback=int(counts[0]),positive_corrective_feedback=int(counts[1]),ledger_queries=int(counts[2]),nonzero_corrections=nonzero,protective_requests=pos,original_policy_exact=True);print(rec,flush=True);res.append(rec);(W/'e07_policy_target_progress.json').write_text(json.dumps(res,indent=2))
   finally:B('hg_event_free',[P],None)(h)
(W/'e07_policy_target_receipt.json').write_text(json.dumps(dict(status='PASS',scope='Targeted archived E07 intervention windows with 240-second warmup; conditional source fixture only. No performance inference.',fixtures=res),indent=2)+'\n')
