"""Native V14 bridge, original batch scanner/router, frozen source inference and matured shadow proxy.
Recorded Jan quote shapes shifted into nine calendar months: not nine-month trading results.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import ctypes as C,calendar,traceback,json,ast
from pathlib import Path
import numpy as np
from v14_source import OriginalV14,D,WIDTH,TARGETS,NAMES,POLICIES
from v13_source import OriginalV13
W=Path(__file__).resolve().parent;v=OriginalV14();ref=OriginalV14();v13=OriginalV13();P=C.c_void_p;I=C.c_int;L=C.c_int64;ptr=lambda a:a.ctypes.data
arr=lambda p,d,n:np.frombuffer((C.c_char*(np.dtype(d).itemsize*n)).from_address(p),d,count=n)
S=C.CFUNCTYPE(I,I,I,I,P,P);R=C.CFUNCTYPE(I,I,I,I,L,L,I,I,P,P,P);T=C.CFUNCTYPE(I,I,I,I,L,L,I,I,I,P,P,P,P);errors=[]
@S
def sc(m,pop,mask,x,o):
 try:arr(o,'f8',WIDTH)[:]=v.static(m,[pop],[mask],arr(x,'f4',72))[0];return 1
 except BaseException:errors.append(traceback.format_exc());return 0
@R
def po(m,pop,mask,dt,t,d,f,x,p,o):
 try:arr(o,'i4',POLICIES)[:]=v.policy(m,pop,mask,dt,t,d,f,arr(x,'f8',WIDTH),arr(p,'i4',4));return 1
 except BaseException:errors.append(traceback.format_exc());return 0
@T
def te(m,pop,mask,dt,t,d,teacher,kind,x,o,y,tg):
 try:
  z=arr(tg,'f8',TARGETS);a=v.teach(m,pop,mask,dt,t,d,teacher,kind,arr(x,'f8',WIDTH),arr(o,'i4',POLICIES),arr(y,'i4',3));z[36:] = a if kind else z[36:]
  if not kind:z[:36]=a
  return 1
 except BaseException:errors.append(traceback.format_exc());return 0
# Execute original predict() with only its four fitting expressions replaced by frozen coefficient loads.
# No call to fit(), no derived coefficients.
source=W/'original_v14/research.py';node=next(n for n in ast.parse(source.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='predict')
class Freeze(ast.NodeTransformer):
 def visit_Assign(self,n):
  if len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('W','A','V','c'):
   if isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='fit':
    key={'W':"H[f'{s}_global']",'A':"H[f'{s}_actual']",'V':"H[f'{s}_virtual']",'c':"H['shadow']"}[n.targets[0].id];n.value=ast.parse(key,mode='eval').body
  return n
node=Freeze().visit(node);assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='fit' for n in ast.walk(node));scope={'np':np,'basis':ref.r['basis']};exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(source),'exec'),scope)
lib=C.CDLL(str(W/'v14_fixture_native.so'))
def B(n,a,r=I):z=getattr(lib,n);z.argtypes=a;z.restype=r;return z
h=B('v14_fixture_new',[S,R,T],P)(sc,po,te);assert h;run=B('v14_fixture_run',[P,P,I,I,I,P,P,P]);read=B('v14_fixture_read',[P,I,I,I,P,P,P,P,P,P]);count=B('v14_fixture_count',[P,I]);free=B('v14_fixture_free',[P],None)
a0=np.fromfile(W/'v14_expected.rows',D);gx=np.fromfile(W/'v14_expected.feat','f4').reshape(-1,72);labels=np.column_stack([a0['valid'],a0['y']]);a13=np.fromfile(W/'v13_expected.rows',D);g13=np.fromfile(W/'v13_expected.feat','f4').reshape(-1,52);assert np.array_equal(a0['f'][a0['pop']!=3],a13['f']);Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);q0=np.fromfile(W/'quotes.bin',Q);n=len(q0);q=np.tile(q0,9);first=lambda m:calendar.timegm((2026,m,1,0,0,0))*1000
for m in range(1,10):q['t'][(m-1)*n:m*n]+=first(m)-first(1)
rec=[];stat=final=labelc=tc=shadowc=early=frozen=0;new=np.zeros((2,8),'i8');displaced=np.zeros((2,8),'i8');pos=0;positive_shadow=0
try:
 for m in range(1,10):
  off=(m-1)*n;shift=first(m)-first(1);p0=np.load(W/f'v13_parent_fixture_{m}.npz');order=np.argsort(p0['d']);p13=np.full((len(a13),2),-1,'i4');p13[a13['pop']!=2]=p0['p'][order];assert np.array_equal(p0['d'][order],a13['f'][a13['pop']!=2]-1);a3=a13.copy();a3['f']+=off;a3['dt']+=shift;a3['t']+=shift;z3=v13.static(m,a3['pop'],a3['mask'],g13);o3=v13.batch(m,a3,p13,z3);p=np.full((len(a0),4),-1,'i4');p[a0['pop']!=3]=np.c_[p13,o3[:,[6,17]]];dd=np.ascontiguousarray(a3['f']-1,'i4');pp=np.ascontiguousarray(a3['pop'],'i4');pa=np.ascontiguousarray(p[a0['pop']!=3],'i4');a=a0.copy();a['f']+=off;a['dt']+=shift;a['t']+=shift;z=ref.static(m,a['pop'],a['mask'],gx);o=ref.batch(m,a,p,z)
  if m>=2:
   for mode in range(2):
    scope['H']=ref.H[mode,m];pred,cost,_=scope['predict'](a,gx,[]);zz=z[:,351+33*mode:384+33*mode];np.testing.assert_allclose(zz[:,:10],pred.reshape(-1,10),rtol=1e-6,atol=1e-7);np.testing.assert_allclose(zz[:,-1],cost,rtol=1e-6,atol=1e-7);frozen+=len(a)*11
  st=np.column_stack([ref.r['shadow'](a,p[:,mode]) for mode in range(2)]);targets=np.array([ref.targets(int(pop),int(mask),yy,oo) for pop,mask,yy,oo in zip(a['pop'],a['mask'],labels,o)])
  assert run(h,ptr(q),off,off+n,len(dd),ptr(dd),ptr(pp),ptr(pa)),errors[-1:] or 'native fixture';cut=off+n-1;assert count(h,0)-pos in (len(a),len(a)+1);meta=np.empty(7,'i8');xx=np.empty(WIDTH,'f8');oo=np.empty(POLICIES,'i4');yy=np.empty(3,'i4');pr=np.empty(4,'i4');tg=np.empty(TARGETS,'f8')
  for i in range(len(a)):
   assert read(h,0,pos+i,cut,ptr(meta),ptr(xx),ptr(oo),ptr(yy),ptr(pr),ptr(tg));assert meta[0]==a['f'][i]-1 and meta[1]==a['f'][i] and meta[4]==a['pop'][i] and meta[5]==a['mask'][i] and meta[6]==m
   np.testing.assert_allclose(xx,z[i],rtol=1e-4,atol=2e-5);stat+=WIDTH;np.testing.assert_array_equal(oo,o[i]);np.testing.assert_array_equal(pr,p[i]);final+=POLICIES
   if meta[2]>=0:np.testing.assert_array_equal(yy,labels[i]);labelc+=3;np.testing.assert_allclose(tg[:36],targets[i],rtol=0,atol=0,equal_nan=True);tc+=36
   else:assert np.isnan(tg[:36]).all()
   if meta[3]>=0:np.testing.assert_allclose(tg[36:],st[i],rtol=1e-6,atol=1e-7);shadowc+=4;positive_shadow+=int((st[i,[0,2]]>0).sum())
   else:assert np.isnan(tg[36:]).all()
   if i%43==0:
    d=int(meta[0]);t=int(meta[2]);sh=int(meta[3]);assert not read(h,0,pos+i,d-1,ptr(meta),ptr(xx),ptr(oo),ptr(yy),ptr(pr),ptr(tg));assert read(h,0,pos+i,d,ptr(meta),ptr(xx),ptr(oo),ptr(yy),ptr(pr),ptr(tg));assert np.all(oo==-2) and np.all(yy==-100000) and np.isnan(tg).all();early+=3
    if t>=0:assert read(h,0,pos+i,t,ptr(meta),ptr(xx),ptr(oo),ptr(yy),ptr(pr),ptr(tg));assert np.isnan(tg).all();early+=1
    if sh>=0:assert read(h,0,pos+i,sh,ptr(meta),ptr(xx),ptr(oo),ptr(yy),ptr(pr),ptr(tg));assert np.isnan(tg[36:]).all();early+=1
  pos=count(h,0);nw=np.array([((o[:,8*k:8*k+8]>=0)&(a['pop']==3)[:,None]).sum(0) for k in range(2)]);dp=np.array([((o[:,8*k:8*k+8]<0)&(p[:,k]>=0)[:,None]).sum(0) for k in range(2)]);new+=nw;displaced+=dp;rec.append(dict(month=m,static_coordinates=len(a)*WIDTH,admission_coordinates=len(a)*POLICIES,new_admissions=nw.tolist(),displaced_parent=dp.tolist()));print('V14 frozen fixture month',m,'passed',flush=True)
finally:free(h)
r=dict(status='PASS',static_coordinates=stat,admission_coordinates=final,label_coordinates=labelc,target_coordinates=tc,shadow_coordinates=shadowc,positive_shadow=positive_shadow,original_frozen_predict_coordinates=frozen,early_rejections=early,policy_names=NAMES,new_admissions=new.tolist(),displaced_parent=displaced.tolist(),months=rec,fit_called=False,scope='Native bridge with V13 received parent fixture outputs, recorded January quote shapes calendar-shifted to all 9 months, archived frozen V14 models, original predict/route/shadow bodies; not later-month backtest. R83_reserve diagnostic only.')
(W/'v14_month_fixture_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items() if k!='months'},indent=2))
