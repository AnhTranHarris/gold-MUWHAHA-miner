"""Real January protected cold-start parity, plus native fixture exercising approved lifecycle interfaces.
January uses archived conditional entry anchors (not a fresh R99 inference). No active candidate financial grade.
"""
import ctypes as C, hashlib, io, json, pathlib, sys, zipfile, tempfile
import numpy as np
from native_trail_bridge import bind, DT
D=pathlib.Path(__file__).resolve().parent; P=C.c_void_p; I=C.c_int; ptr=lambda a:a.ctypes.data
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);lib=C.CDLL(sys.argv[1]);bind(lib)
lib.configure_watchdog.argtypes=[I];lib.configure_leverage.argtypes=[C.c_double];lib.configure_governor.argtypes=[I,P,I];lib.configure_hold.argtypes=[P,P,P,P,I];lib.configure_cliff.argtypes=[P,P,P,I,I];lib.configure_capital.argtypes=[P,P,I];lib.configure_release.argtypes=[I,I,I,I,I,P];lib.configure_coop_trace.argtypes=[C.c_char_p];lib.stream.argtypes=[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[C.c_double]*3+[I,I,I];lib.stream.restype=None

def run(q,f,s,capital,lat,trail=0,path=None,active=None,entry=None,shadow=None,windows=None):
 n=len(f);off=np.zeros(n+1,'i4');ei=np.empty(0,'i4');eb=np.empty(0,'i1');ef=np.empty(0,'f4');eu=np.empty(0,'u1'); args=(off,ei,eb,off,ei,ef,ef,eu);h=[None]*4;early=0
 if active is not None:args,h,early,ear=active
 else:ear=(off,ei,eb,ef)
 lib.configure_leverage(500.);lib.configure_watchdog(0);w=np.loadtxt(D/'session_windows_2026.csv',delimiter=',',skiprows=1,dtype='i8') if windows is None else windows;lib.configure_governor(2,ptr(w),len(w));lib.configure_hold(*h,3 if active else 0);lib.configure_cliff(None,None,None,0,0);lib.configure_capital(None,None,0);lib.configure_release(-1,-1,-1,0,0,None);lib.configure_coop_trace(None)
 assert lib.hg_trail_configure(trail,None if entry is None else ptr(entry),0 if entry is None else len(entry),None if shadow is None else ptr(shadow),0 if shadow is None else len(shadow),None if path is None else str(path).encode())
 st=np.array([capital*100,capital*100,capital*100,0,0,capital*100,1e20,1e20,0,0,0],'f8');o=np.zeros((n,17),'i8');o[:,1:5]=-1;diag=np.zeros(36,'i8')
 lib.stream(ptr(q),len(q),len(q),ptr(f),ptr(s),n,*map(ptr,args),2,lat,1,ptr(st),ptr(o),ptr(diag),*map(ptr,ear),0.,0.,0.,early,1,int(f[0]));lib.hg_trail_finish();return o,st,diag,[int(lib.hg_trail_stat(i)) for i in range(16)]

def real_parity():
 root=pathlib.Path('/mnt/data');raw=pathlib.Path('/tmp/r08a02/month01.bin');zpath=root/'HybridGate_Operational_Governor_R03_Full_Comparison_20261130.zip'
 with zipfile.ZipFile(zpath) as z:
  pins=json.loads(z.read('quote_pins.json'));print('quote pins',str(pins)[:300]);
  with np.load(io.BytesIO(z.read('receipts/month01.npz')),allow_pickle=False) as r:
   f=np.ascontiguousarray(r['f'],'i4');s=np.ascontiguousarray(r['s'],'i1');meta=json.loads(str(r['metadata']));q=np.memmap(raw,Q,'r');dig=hashlib.file_digest(raw.open('rb'),'sha256').hexdigest();assert dig in json.dumps(pins)
   out=[]
   for cap in (100,500):
    key=next(k for k,v in meta.items() if v['record']['scenario']=='ladder' and v['record']['initial_capital']==cap and v['record']['latency_ms']==0);alias=meta[key]['receipt_alias'];o0=r['base'].copy();
    if alias!='base':o0[r['idx_'+alias]]+=r['delta_'+alias]
    assert hashlib.sha256(o0.tobytes()).hexdigest()==meta[key]['receipt_sha256']
    for mode in (0,1):
     o,st,diag,stats=run(q,f,s,cap,0,mode)
     assert np.array_equal(o,o0),(cap,mode,'receipt mismatch',np.sum(o!=o0))
     assert np.array_equal(st,r['state_'+key]),(cap,mode,'account state mismatch')
     assert np.array_equal(diag,r['diag_'+key]),(cap,mode,'diagnostic mismatch')
     out.append(dict(capital=cap,mode=mode,anchors=len(f),closed=int((o[:,14]>0).sum()),receipt_sha256=hashlib.sha256(o.tobytes()).hexdigest(),state_exact=True,diagnostics_exact=True))
     print('PARITY',out[-1],flush=True)
 return out
def fixture():
 # Synthetic forecasts are interface test values, not fitted historical models.
 q=np.zeros(100,Q);q['t']=100000+100*np.arange(len(q));q['b']=500000;q['a']=q['b']+2
 q['b'][2]=500104;q['b'][3]=500224;q['b'][4]=500100;q['b'][5]=500095;q['a']=q['b']+2
 f=np.array([1],'i4');s=np.array([0],'i1');w=np.array([[0,1000000,1000000,1000000]],'i8');off=np.array([0,1],'i4');j7=np.array([2],'i4');ch=np.array([[35,0,0,0]],'i1');j9=np.array([3],'i4');score=np.zeros((1,13),'f4');score[0,6]=1.;pred=np.zeros_like(score);pred[0,6]=3.;mask=np.zeros_like(score,dtype='u1');mask[0,6]=1
 ha=np.array([35],'i1');ht=np.array([1],'i1');hp=np.array([[1.,1.,.95]],'f4');h=[ptr(x) for x in (off,ha,ht,hp)];ev=np.array([0],'i1');z=np.zeros((1,65),'f4');z[0,0]=z[0,60]=-1.;z[0,1]=z[0,61]=.2
 active=((off,j7,ch,off,j9,score,pred,mask),h,13,(off,j7,ev,z));entry=np.zeros((1,16),'f4')
 with tempfile.TemporaryDirectory() as td:
  path=pathlib.Path(td)/'ep.bin';a=run(q,f,s,100,0,0,active=active,windows=w);b=run(q,f,s,100,0,1,path,active=active,entry=entry,windows=w)
  assert all(np.array_equal(x,y) for x,y in zip(a[:3],b[:3]));o=b[0];assert o[0,8]>0 and o[0,9]==6 and o[0,2]==4 and o[0,1]==5,o
  ep=np.fromfile(path,dtype=DT);assert len(ep)>=2;ctx=ep['ctx']['x'];assert np.any(ctx[:,3]>.9) and np.any(ctx[:,7]>0) and np.any(ctx[:,9]<0);assert np.any(ep['group']//6==3) and np.any(ep['group']//6==5)
  return dict(synthetic_fixture=True,hft07_commits=int(o[0,8]),hft09_contract=int(o[0,9]),plerci_score_observed=True,pending_exit_priority=True,request=int(o[0,2]),settlement=int(o[0,1]),episodes=len(ep),observer_parity=True)
if __name__=='__main__':
 result={'active_inherited_contract_fixture':fixture(),'scope':'Synthetic forecast interface test only. Real warm replay evaluated separately.'};(D.parent/'integration_receipt.json').write_text(json.dumps(result,indent=2));print(result)
