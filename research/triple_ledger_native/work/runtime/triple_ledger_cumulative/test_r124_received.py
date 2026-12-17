"""Run the actual V19 native received-stage class with original V17 input rows.
A focused component fixture: not a full assembled trading replay.
"""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import ctypes as C, pathlib, sys, traceback, json, hashlib
import numpy as np
from v19_source import OriginalV19,WIDTH,POLICIES,ROOT
from v9_source import load
from verify_v19 import S
from test_v19_frozen import batch
P=C.c_void_p;I=C.c_int;L=C.c_int64;F=C.c_float
CB=C.CFUNCTYPE(I,I,I,I,I,L,L,L,I,I,P,P,P,P,P)
ptr=lambda x:x.ctypes.data
view=lambda p,d,n:np.frombuffer((C.c_char*(np.dtype(d).itemsize*n)).from_address(p),d,count=n)
QT=np.dtype([('t','i8'),('b','i4'),('a','i4')]);D=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('mask','<i4'),('pop','<i4'),('idx','<i4'),('y','<i4',(2,)),('pad','<i4')]);T=pathlib.Path(sys.argv[1]);RAW=pathlib.Path(sys.argv[2]);M=tuple(map(int,sys.argv[3:])) or tuple(range(3,10));NQUOTE=12000
lib=C.CDLL(str(ROOT/'r124_received_fixture.so'))
def fn(name,args,ret=I):f=getattr(lib,name);f.argtypes=args;f.restype=ret;return f
make=fn('make',[I,I,P,P,P,P,CB],P);step=fn('step',[P,P,I]);count=fn('count',[P,I]);read=fn('read',[P,I,I,L,P,P,P,P,P,P]);release=fn('release',[P],None)
archive=load(ROOT/'original_v19/pack_decisions.py',{'decode'})['decode'];src=OriginalV19();union=np.load(ROOT/'v16_archive_union_all_months.npz');results=[]
for month in M:
 q=np.fromfile(RAW/f'month{month:02}.bin',QT,count=NQUOTE);r0=np.memmap(T/f'm{month}.rows',D,'r');r=np.array(r0[:np.searchsorted(r0['f'],len(q),'left')]);N=len(r);z=[np.array(np.memmap(T/f'm{month}.{k}',S,'r')[:N]) for k in range(3)];f=np.ascontiguousarray(r['f']);pop=np.ascontiguousarray(r['pop']);mask=np.ascontiguousarray(r['mask']);parent=np.full((N,2),-1,'i1');f0=union[f'f{month}'];i=np.searchsorted(f0,len(q));loc=np.searchsorted(f,f0[:i]);np.testing.assert_array_equal(f[loc],f0[:i]);parent[loc]=union[f'p{month}'][:i]
 # Independent vectorized original scoring on original received-stage scan, not the native scalar callback.
 Z,O,Pr,sc=batch(src,month,r,parent,z);arc=archive(np.load(ROOT/'original_v19'/f'packed{month}.npz'));np.testing.assert_array_equal(arc['f'][:N],f);src.origin.clear();errors=[]
 @CB
 def cb(m,origin,d,k,dt,dec,fill,g,eligible,p,x,o,pol,pr):
  try:
   a,b,c=src.stage(m,origin,d,k,dt,dec,fill,g,eligible,view(p,'i4',2),view(x,'f4',72));view(o,'f8',WIDTH)[:]=a;view(pol,'i4',POLICIES)[:]=b;view(pr,'f4',POLICIES)[:]=c;return 1
  except BaseException:errors.append(traceback.format_exc());return 0
 h=make(len(q),N,ptr(f),ptr(pop),ptr(mask),ptr(parent),cb);assert h
 try:
  for j in range(len(q)):assert step(h,ptr(q),j),errors
  m=np.empty(9,'i8');x=np.empty(WIDTH,'f8');o=np.empty(2*POLICIES,'i4');pr=np.empty(POLICIES,'f4');y=np.empty(5,'i4');p=np.empty(2,'i4');nread=count(h,0);nmature=count(h,1);checks=0;early=0;admissions=0;correct=0;targets=0;wanted=np.full((3,N,4),-1,'i4');seen=set()
  for mode in (0,1):
   for stage in (1,2):
    tag=f'{mode}_R124_delay{stage}_correct';ids=arc[tag+'_i'];sel=ids<N;ids=ids[sel];st=arc[tag+'_k'][sel];sd=arc[tag+'_s'][sel];wanted[st,ids,mode*2+stage-1]=sd
  for i in range(nread):
   assert read(h,0,i,len(q)-1,ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));a=m.copy();j=int(np.searchsorted(f,a[0]+1));k=int(a[3]);assert f[j]==a[0]+1 and int(a[1])==int(z[k][j]['d']) and int(a[2])==int(z[k][j]['f']);np.testing.assert_array_equal(x[:72],z[k][j]['x']);np.testing.assert_allclose(x,Z[k,j],rtol=5e-5,atol=5e-6,equal_nan=True);np.testing.assert_array_equal(p,parent[j]);np.testing.assert_array_equal(o[:48],O[k,j]);np.testing.assert_allclose(pr,Pr[k,j],rtol=5e-5,atol=5e-6);assert not (o==-2).any();checks+=WIDTH+POLICIES
   got=o[48+np.array([7,10,31,34])];np.testing.assert_array_equal(got,wanted[k,j]);admissions+=int((got>=0).sum());correct+=int(sum(got[b]>=0 and got[b]!=parent[j,b//2] for b in range(4)));seen.add((k,j));assert not read(h,0,i,int(a[1]),ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));early+=1
   if a[4]>=0:
    assert read(h,0,i,int(a[4]),ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));assert np.all(y==-100000);early+=1
    assert read(h,0,i,len(q)-1,ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));np.testing.assert_array_equal(y,[z[k][j][s] for s in ('valid','b','s','delta1','delta5')]);targets+=5
  expected={(k,j) for k in range(3) for j in range(N) if z[k][j]['f']<len(q)};assert seen==expected
  for i in range(nmature):
   if not read(h,1,i,len(q)-1,ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p)):continue
   mat=int(m[4]);assert not read(h,1,i,mat,ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));early+=1
  rr=dict(month=month,quotes=len(q),anchors=N,stage_records=nread,mature_records=nmature,coordinates=checks,target_coordinates=targets,archived_r124_admissions=admissions,corrected_directions=correct,premature_reads_rejected=early);results.append(rr);print(rr,flush=True)
 finally:release(h)
(ROOT/'r124_received_receipt.json').write_text(json.dumps(dict(status='PASS_NATIVE_RECEIVED_COMPONENT',fit_called=False,months=results,scope='Actual V19 native received-stage class with pinned original V17 source frames; scalar frozen callback vs original batch and archived route. No assembled trading authority change.'),indent=2)+'\n')
