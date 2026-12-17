"""V15 native source bridge versus original topology, frozen heads and batch source functions.
Recorded January prices shifted by calendar month only; not later-month market replay.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import ctypes as C,calendar,traceback,json
from pathlib import Path
import numpy as np
from v15_source import OriginalV15,D,WIDTH,TARGETS,NAMES,POLICIES
from v14_source import OriginalV14
from v13_source import OriginalV13
W=Path(__file__).resolve().parent;v=OriginalV15();ref=OriginalV15();v14=OriginalV14();v13=OriginalV13();P=C.c_void_p;I=C.c_int;L=C.c_int64;ptr=lambda a:a.ctypes.data
arr=lambda p,d,n:np.frombuffer((C.c_char*(np.dtype(d).itemsize*n)).from_address(p),d,count=n)
S=C.CFUNCTYPE(I,I,I,I,I,P,P,P);R=C.CFUNCTYPE(I,I,I,I,I,L,L,I,I,P,P,P);T=C.CFUNCTYPE(I,I,I,I,I,L,L,I,I,I,P,P,P,P);errors=[]
@S
def sc(m,pop,mask,old,x,z,o):
 try:arr(o,'f8',WIDTH)[:]=v.static(m,[pop],[mask],[old],arr(x,'f4',72),arr(z,'f4',84))[0];return 1
 except BaseException:errors.append(traceback.format_exc());return 0
@R
def po(m,pop,mask,old,dt,t,d,f,x,p,o):
 try:arr(o,'i4',POLICIES)[:]=v.policy(m,pop,mask,old,dt,t,d,f,arr(x,'f8',WIDTH),arr(p,'i4',4));return 1
 except BaseException:errors.append(traceback.format_exc());return 0
@T
def te(m,pop,mask,old,dt,t,d,teacher,kind,x,o,y,tg):
 try:
  z=arr(tg,'f8',TARGETS);a=v.teach(m,pop,mask,old,dt,t,d,teacher,kind,arr(x,'f8',WIDTH),arr(o,'i4',POLICIES),arr(y,'i4',3));z[62:] = a if kind else z[62:]
  if not kind:z[:62]=a
  return 1
 except BaseException:errors.append(traceback.format_exc());return 0
lib=C.CDLL(str(W/'v15_fixture_native.so'))
def B(n,a,r=I):z=getattr(lib,n);z.argtypes=a;z.restype=r;return z
h=B('v15_fixture_new',[S,R,T],P)(sc,po,te);assert h;run=B('v15_fixture_run',[P,P,I,I,I,P,P,P,P,P,P]);read=B('v15_fixture_read',[P,I,I,I,P,P,P,P,P,P]);count=B('v15_fixture_count',[P,I]);free=B('v15_fixture_free',[P],None)
a0=np.fromfile(W/'v14_expected.rows',D);gx=np.fromfile(W/'v14_expected.feat','f4').reshape(-1,72);top=np.fromfile(W/'v15_expected.top','f4').reshape(-1,84);labels=np.column_stack([a0['valid'],a0['y']]);a13=np.fromfile(W/'v13_expected.rows',D);g13=np.fromfile(W/'v13_expected.feat','f4').reshape(-1,52);assert np.array_equal(a0['f'][a0['pop']!=3],a13['f']);Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);q0=np.fromfile(W/'quotes.bin',Q);n=len(q0);q=np.tile(q0,9);first=lambda m:calendar.timegm((2026,m,1,0,0,0))*1000
for m in range(1,10):q['t'][(m-1)*n:m*n]+=first(m)-first(1)
rec=[];stat=final=labelc=tc=counterc=early=0;new=np.zeros((2,12),'i8');displaced=np.zeros((2,12),'i8');pos=0;nonzero=0;positive=0;negative=0
try:
 for m in range(1,10):
  off=(m-1)*n;shift=first(m)-first(1);p0=np.load(W/f'v13_parent_fixture_{m}.npz');order=np.argsort(p0['d']);p13=np.full((len(a13),2),-1,'i4');p13[a13['pop']!=2]=p0['p'][order];assert np.array_equal(p0['d'][order],a13['f'][a13['pop']!=2]-1);a3=a13.copy();a3['f']+=off;a3['dt']+=shift;a3['t']+=shift;z3=v13.static(m,a3['pop'],a3['mask'],g13);o3=v13.batch(m,a3,p13,z3);p=np.full((len(a0),4),-1,'i4');p[a0['pop']!=3]=np.c_[p13,o3[:,[6,17]]];a=a0.copy();a['f']+=off;a['dt']+=shift;a['t']+=shift;z14=v14.static(m,a['pop'],a['mask'],gx);o14=v14.batch(m,a,p,z14);p[:,2:]=o14[:,[1,8]]
  dd=np.ascontiguousarray(a['f']-1,'i4');pp=np.ascontiguousarray(a['pop'],'i4');ma=np.ascontiguousarray(a['mask'],'i4');old=np.ascontiguousarray(a['pad'],'i4');pa=np.ascontiguousarray(p,'i4');z=ref.static(m,a['pop'],a['mask'],a['pad'],gx,top);o=ref.batch(m,a,p,z);co=[ref.r['ca'](a,np.ascontiguousarray(p[:,mode],'i1')) for mode in range(2)];ct=np.column_stack([np.c_[co[mode],np.arcsinh(co[mode][:,1]/100),((p[:,mode]<0)&(co[mode][:,0]>0)&(a['t']-a['dt']<=2000)).astype(int)] for mode in range(2)]);targets=np.array([ref.targets(int(pop),int(mask),int(old),yy,oo) for pop,mask,old,yy,oo in zip(a['pop'],a['mask'],a['pad'],labels,o)])
  assert run(h,ptr(q),off,off+n,len(dd),ptr(dd),ptr(pp),ptr(ma),ptr(old),ptr(gx),ptr(pa)),errors[-1:] or 'native fixture';cut=off+n-1;assert count(h,0)-pos==len(a);meta=np.empty(8,'i8');xx=np.empty(WIDTH,'f8');oo=np.empty(POLICIES,'i4');yy=np.empty(3,'i4');pr=np.empty(4,'i4');tg=np.empty(TARGETS,'f8')
  for i in range(len(a)):
   assert read(h,0,pos+i,cut,ptr(meta),ptr(xx),ptr(oo),ptr(yy),ptr(pr),ptr(tg));assert meta[0]==a['f'][i]-1 and meta[1]==a['f'][i] and meta[4]==a['pop'][i] and meta[5]==a['mask'][i] and meta[6]==m and meta[7]==a['pad'][i]
   np.testing.assert_allclose(xx,z[i],rtol=1e-4,atol=2e-5);stat+=WIDTH;np.testing.assert_array_equal(oo,o[i]);np.testing.assert_array_equal(pr,p[i]);final+=POLICIES
   if meta[2]>=0:np.testing.assert_array_equal(yy,labels[i]);labelc+=3;np.testing.assert_allclose(tg[:62],targets[i],rtol=0,atol=0,equal_nan=True);tc+=62
   else:assert np.isnan(tg[:62]).all()
   if meta[3]>=0:
    np.testing.assert_allclose(tg[62:],ct[i],rtol=1e-6,atol=1e-7);counterc+=10;nonzero+=int((ct[i,[1,6]]!=0).sum());positive+=int((ct[i,[1,6]]>0).sum());negative+=int((ct[i,[1,6]]<0).sum())
   else:assert np.isnan(tg[62:]).all()
   if i%43==0:
    d=int(meta[0]);t=int(meta[2]);sh=int(meta[3]);assert not read(h,0,pos+i,d-1,ptr(meta),ptr(xx),ptr(oo),ptr(yy),ptr(pr),ptr(tg));assert read(h,0,pos+i,d,ptr(meta),ptr(xx),ptr(oo),ptr(yy),ptr(pr),ptr(tg));assert np.all(oo==-2) and np.all(yy==-100000) and np.isnan(tg).all();early+=3
    if t>=0:assert read(h,0,pos+i,t,ptr(meta),ptr(xx),ptr(oo),ptr(yy),ptr(pr),ptr(tg));assert np.isnan(tg).all();early+=1
    if sh>=0:assert read(h,0,pos+i,sh,ptr(meta),ptr(xx),ptr(oo),ptr(yy),ptr(pr),ptr(tg));assert np.isnan(tg[62:]).all();early+=1
  pos=count(h,0);nw=np.array([((o[:,12*k:12*k+12]>=0)&(a['pop']==3)[:,None]).sum(0) for k in range(2)]);dp=np.array([((o[:,12*k:12*k+12]<0)&(p[:,k]>=0)[:,None]).sum(0) for k in range(2)]);new+=nw;displaced+=dp;rec.append(dict(month=m,static_coordinates=len(a)*WIDTH,admission_and_context_coordinates=len(a)*POLICIES,new_admissions=nw.tolist(),displaced_parent=dp.tolist()));np.savez_compressed(W/f'v15_parent_fixture_{m}.npz',d=dd,pop=pp,mask=ma,old=old,p=p,o=o);print('V15 frozen fixture month',m,'passed',flush=True)
finally:free(h)
r=dict(status='PASS',static_coordinates=stat,admission_and_context_coordinates=final,label_coordinates=labelc,target_coordinates=tc,counter_coordinates=counterc,nonzero_counter=nonzero,positive_counter=positive,negative_counter=negative,early_rejections=early,policy_names=NAMES,new_admissions=new.tolist(),displaced_parent=displaced.tolist(),months=rec,fit_called=False,scope='Native bridge with original V14 parent/adviser fixture outputs, recorded January quote shapes calendar-shifted to all 9 months, archived V15 coefficients and state books, original predict/route/state_route/counter bodies; not later-month backtest.')
(W/'v15_month_fixture_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items() if k!='months'},indent=2))
