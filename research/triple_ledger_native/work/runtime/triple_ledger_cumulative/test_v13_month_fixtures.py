"""V13 actual native bridge, original batch routers and archived model heads.
Recorded January quote shape shifted into nine months; not historical month returns.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import ctypes as C,calendar,traceback,json
from pathlib import Path
import numpy as np
from v13_source import OriginalV13,D,WIDTH,TARGETS,NAMES
W=Path(__file__).resolve().parent;v=OriginalV13();ref=OriginalV13();P=C.c_void_p;I=C.c_int;L=C.c_int64;ptr=lambda a:a.ctypes.data
arr=lambda p,d,n:np.frombuffer((C.c_char*(np.dtype(d).itemsize*n)).from_address(p),d,count=n)
S=C.CFUNCTYPE(I,I,I,I,P,P);R=C.CFUNCTYPE(I,I,I,I,L,L,I,I,P,P,P);T=C.CFUNCTYPE(I,I,I,I,L,L,I,I,P,P,P,P,P);errors=[]
@S
def sc(m,pop,mask,x,o):
 try:arr(o,'f8',WIDTH)[:]=v.static(m,[pop],[mask],arr(x,'f4',52))[0];return 1
 except BaseException:errors.append(traceback.format_exc());return 0
@R
def po(m,pop,mask,dt,t,d,f,x,p,o):
 try:arr(o,'i4',22)[:]=v.policy(m,pop,mask,dt,t,d,f,arr(x,'f8',WIDTH),arr(p,'i4',2));return 1
 except BaseException:errors.append(traceback.format_exc());return 0
@T
def te(m,pop,mask,dt,t,d,teacher,x,o,y,nb,tg):
 try:arr(tg,'f8',44)[:]=v.teach(m,pop,mask,dt,t,d,teacher,arr(x,'f8',WIDTH),arr(o,'i4',22),arr(y,'i4',3),arr(nb,'i4',8));return 1
 except BaseException:errors.append(traceback.format_exc());return 0
lib=C.CDLL(str(W/'v13_fixture_native.so'))
def B(n,a,r=I):z=getattr(lib,n);z.argtypes=a;z.restype=r;return z
h=B('v13_fixture_new',[S,R,T],P)(sc,po,te);assert h;run=B('v13_fixture_run',[P,P,I,I,I,P,P,P]);read=B('v13_fixture_read',[P,I,I,I,P,P,P,P,P,P]);count=B('v13_fixture_count',[P,I]);free=B('v13_fixture_free',[P],None)
a0=np.fromfile(W/'v13_expected.rows',D);gx=np.fromfile(W/'v13_expected.feat','f4').reshape(-1,52);near=np.full((len(a0),8),-1000000,'i4');near[a0['pop']==2]=np.fromfile(W/'v13_expected.neighbor','i4').reshape(-1,8);labels=np.column_stack([a0['valid'],a0['y']]);Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);q0=np.fromfile(W/'quotes.bin',Q);n=len(q0);q=np.tile(q0,9);first=lambda m:calendar.timegm((2026,m,1,0,0,0))*1000
for m in range(1,10):q['t'][(m-1)*n:m*n]+=first(m)-first(1)
rec=[];stat=final=labelc=nc=tc=early=0;new=np.zeros((2,11),'i8');displaced=np.zeros((2,11),'i8');pos=0
try:
 for m in range(1,10):
  p0=np.load(W/f'v13_parent_fixture_{m}.npz');order=np.argsort(p0['d']);off=(m-1)*n;dd=np.ascontiguousarray(p0['d'][order]+off,'i4');pp=np.ascontiguousarray(p0['pop'][order],'i4');pa=np.ascontiguousarray(p0['p'][order],'i4');p=np.full((len(a0),2),-1,'i4');p[a0['pop']!=2]=pa;assert np.array_equal(dd,a0['f'][a0['pop']!=2]+off-1);a=a0.copy();a['f']+=off;a['dt']+=first(m)-first(1);a['t']+=first(m)-first(1);z=ref.static(m,a['pop'],a['mask'],gx);o=ref.batch(m,a,p,z);assert run(h,ptr(q),off,off+n,len(dd),ptr(dd),ptr(pp),ptr(pa)),errors[-1:] or 'native fixture';cut=off+n-1;assert count(h,0)-pos in (len(a),len(a)+1);meta=np.empty(7,'i8');xx=np.empty(WIDTH,'f8');oo=np.empty(22,'i4');yy=np.empty(3,'i4');nb=np.empty(8,'i4');tg=np.empty(TARGETS,'f8')
  for i in range(len(a)):
   assert read(h,0,pos+i,cut,ptr(meta),ptr(xx),ptr(oo),ptr(yy),ptr(nb),ptr(tg));assert meta[0]==a['f'][i]-1 and meta[1]==a['f'][i] and meta[4]==a['pop'][i] and meta[5]==a['mask'][i] and meta[6]==m
   np.testing.assert_allclose(xx,z[i],rtol=1e-4,atol=2e-5);stat+=WIDTH;np.testing.assert_array_equal(oo,o[i]);final+=22
   if meta[2]>=0:np.testing.assert_array_equal(yy,labels[i]);labelc+=3
   if meta[3]>=0:np.testing.assert_array_equal(nb,near[i]);nc+=8;np.testing.assert_allclose(tg,ref.targets(a['pop'][i],a['mask'][i],labels[i],near[i],o[i]),rtol=0,atol=0,equal_nan=True);tc+=TARGETS
   else:assert np.isnan(tg).all()
   if i%43==0:
    d=int(meta[0]);t=int(meta[3]);assert not read(h,0,pos+i,d-1,ptr(meta),ptr(xx),ptr(oo),ptr(yy),ptr(nb),ptr(tg));assert read(h,0,pos+i,d,ptr(meta),ptr(xx),ptr(oo),ptr(yy),ptr(nb),ptr(tg));assert np.all(oo==-2) and np.all(yy==-100000) and np.isnan(tg).all();early+=3
    if t>=0:assert read(h,0,pos+i,t,ptr(meta),ptr(xx),ptr(oo),ptr(yy),ptr(nb),ptr(tg));assert np.isnan(tg).all();early+=1
  pos=count(h,0);nw=np.array([((o[:,11*k:11*k+11]>=0)&(a['pop']==2)[:,None]).sum(0) for k in range(2)]);dp=np.array([((o[:,11*k:11*k+11]<0)&(p[:,k]>=0)[:,None]).sum(0) for k in range(2)]);new+=nw;displaced+=dp;rec.append(dict(month=m,static_coordinates=len(a)*WIDTH,admission_coordinates=len(a)*22,new_admissions=nw.tolist(),displaced_parent=dp.tolist()));print('V13 frozen fixture month',m,'passed',flush=True)
finally:free(h)
r=dict(status='PASS',static_coordinates=stat,admission_coordinates=final,label_coordinates=labelc,neighbor_coordinates=nc,target_coordinates=tc,early_rejections=early,policy_names=NAMES,new_admissions=new.tolist(),displaced_parent=displaced.tolist(),months=rec,fit_called=False,scope='Native bridge with V12 received parent fixture outputs, recorded January quote shapes calendar-shifted to all 9 months, original frozen V13 models and original batch router as reference; not later-month backtest.')
(W/'v13_month_fixture_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items() if k!='months'},indent=2))
