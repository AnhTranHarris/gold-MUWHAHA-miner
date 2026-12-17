"""Targeted genuine R66 branch witnesses, not representative performance tests.
Use complete quote prefixes, original archived V11 current parent inputs and V12
source feature rows, no archived R66 outputs as callback inputs. Earlier V12
candidate callbacks are deliberately omitted: R66 depends on immutable prior
state and current peer/path forecast, not current-month R62 streaming state.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import ctypes as C,hashlib,io,json,sys,traceback,zipfile
from pathlib import Path
import numpy as np
from r66_r68_connection import HistoricalV12,QT
from v12_source import WIDTH
from v9_source import ROW,load
W=Path(__file__).resolve().parent;T=Path(sys.argv[1]);RAW=Path(sys.argv[2]);vault=Path(sys.argv[3]);SRC=W/'original_v12'
E=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('reason','<i4'),('native','<i4'),('y','<i4',(2,))],align=True)
decode=load(SRC/'research.py',{'decode'})['decode'];pins={Path(p).name:h for h,p in (x.split() for x in (SRC/'DEPENDENCIES.sha256').read_text().splitlines())}
with zipfile.ZipFile(vault) as a:blob=a.read('archives/AOVL30_v11_trajectory_opportunity_research.zip')
assert hashlib.sha256(blob).hexdigest()==pins['AOVL30_v11_trajectory_opportunity_research.zip'];arc=zipfile.ZipFile(io.BytesIO(blob));P=C.c_void_p;I=C.c_int;L=C.c_int64
lib=C.CDLL(str(W/'v12_fixture_native.so'))
def bind(name,args,ret=I):
 f=getattr(lib,name);f.argtypes=args;f.restype=ret;return f
ST=C.CFUNCTYPE(I,I,I,P,P,P);PO=C.CFUNCTYPE(I,I,I,L,L,I,I,P,P,P);TE=C.CFUNCTYPE(I,I,I,L,L,I,I,P,P,P,P,P)
new=bind('v12_fixture_new',[ST,PO,TE],P);free=bind('v12_fixture_free',[P],None);run=bind('v12_fixture_run',[P,P,I,I,I,P,P,P,P]);read=bind('v12_fixture_read',[P,I,I,P,P,P,P]);targets=bind('v12_fixture_targets',[P,I,I,P]);ptr=lambda a:a.ctypes.data
def arr(p,d,n):return np.frombuffer((C.c_char*(np.dtype(d).itemsize*n)).from_address(p),d,count=n)
def both(z,k,n,e):return np.r_[decode(z,k+'_native',n),decode(z,k+'_event',e)]
def getz(fn):return np.load(io.BytesIO(arc.read('AOVL30_v11/'+fn)),allow_pickle=False)
results=[]
for m,requested in ((6,[(0,1)]),(7,[(1,0),(1,1)]),(9,[(0,0)])):
 a=np.fromfile(T/f'n{m}.bin',ROW);e=np.fromfile(T/f'e{m}.events',E);n,ne=len(a),len(e);f=np.r_[a['f'],e['f']];g=np.r_[np.zeros(n,'i4'),e['reason']];pp=[];expected=[];base=[];chosen=[]
 for mode in (0,1):
  ze=getz(f'event_decisions_{mode}_{m}.npz');zc=getz(f'competitive_decisions_{mode}_{m}.npz');p=np.column_stack([both(ze,k,n,ne) for k in ('R50_clock','R51_quality','R52_cash','R53_probe_union','R54_volume')]+[both(zc,k,n,ne) for k in ('R55_polarity','R56_capacity')]);pp.append(p)
  z=np.load(SRC/f'path_decisions_{mode}_{m}.npz');b=both(z,'parent',n,ne);o=both(z,'R66_peer_deferral',n,ne);np.testing.assert_array_equal(b,p[:,5 if mode==0 else 1]);base.append(b);expected.append(o)
  for md,side in requested:
   if md!=mode:continue
   ix=np.flatnonzero((b==side)&(o==1-side));assert len(ix);j=int(ix[np.argmin(f[ix])]);chosen.append((j,mode,side))
 chosen.sort(key=lambda r:f[r[0]]);ix=np.array([r[0] for r in chosen]);ff=np.ascontiguousarray(f[ix],'i4');dd=np.ascontiguousarray(ff-1,'i4');gg=np.ascontiguousarray(g[ix],'i4');p=np.ascontiguousarray(np.column_stack(pp)[ix],'i4');x=np.empty((len(ix),60),'f4')
 for k,j in enumerate(ix):
  filename=T/f'e{m}.{"native" if j<n else "features"}'
  assert hashlib.file_digest(filename.open('rb'),'sha256').hexdigest()==pins[filename.name]
  x[k]=np.memmap(filename,'f4','r').reshape(-1,60)[j if j<n else j-n]
 v=HistoricalV12(RAW/f'month{m:02}.bin',m);end=int(np.searchsorted(v._q['t'],int(v._q['t'][ff[-1]])+32000,'left'))+2;assert end<len(v._q);q=np.array(v._q[:end],copy=True);v.verify_prefix(q);errors=[]
 @ST
 def static(m,g,dc,x,out):
  try:arr(out,'f8',WIDTH)[:]=v.static(m,[g],arr(dc,'f4',160),arr(x,'f4',60))[0];return 1
  except BaseException:errors.append(traceback.format_exc());return 0
 @PO
 def policy(m,g,dt,t,d,f,x,p,out):
  try:arr(out,'i4',28)[:]=v.policy(m,g,dt,t,d,f,arr(x,'f8',WIDTH),arr(p,'i4',14));return 1
  except BaseException:errors.append(traceback.format_exc());return 0
 @TE
 def teach(m,g,dt,t,d,teacher,x,p,o,y,out):
  try:arr(out,'f8',46)[:]=v.teach(m,g,dt,t,d,teacher,arr(x,'f8',WIDTH),arr(p,'i4',14),arr(o,'i4',28),arr(y,'i4',15));return 1
  except BaseException:errors.append(traceback.format_exc());return 0
 h=new(static,policy,teach);assert h
 try:
  assert run(h,ptr(q),0,len(q),len(dd),ptr(dd),ptr(gg),ptr(x),ptr(p)),errors;assert not errors
  for k,(j,mode,side) in enumerate(chosen):
   meta=np.empty(5,'i8');z=np.empty(WIDTH,'f8');o=np.empty(28,'i4');y=np.empty(15,'i4');tar=np.empty(46,'f8');d=int(dd[k]);assert read(h,d,len(q)-1,ptr(meta),ptr(z),ptr(o),ptr(y));got=int(o[14*mode+10]);assert got==int(expected[mode][j])==1-side
   assert targets(h,d,len(q)-1,ptr(tar));assert not targets(h,d,int(meta[2]),ptr(tar));assert not read(h,d,d-1,ptr(meta),ptr(z),ptr(o),ptr(y))
   results.append(dict(month=m,schedule=mode,parent_side=side,fill=int(ff[k]),corrected_side=got,received_quotes=len(q),mature_target=True,early_rejections=2))
  print('month',m,'native R66 genuine targeted corrections',results[-len(chosen):],flush=True)
 finally:free(h)
assert {(r['schedule'],r['parent_side']) for r in results}=={(0,0),(0,1),(1,0),(1,1)}
(W/'r66_native_witness_receipt.json').write_text(json.dumps(dict(status='PASS_TARGETED_NATIVE_R66_CORRECTIONS',witnesses=results,fit_called=False,authority_changed=False,scope='Four deliberately selected original archived correction anchors; complete genuine received quote prefixes, sparse callbacks. R66 branch only; no R62 stream or representative performance claims.'),indent=2)+'\n')
