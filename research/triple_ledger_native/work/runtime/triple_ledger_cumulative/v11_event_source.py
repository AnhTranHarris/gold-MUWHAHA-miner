"""Original V11 R50–R56 independent quote event models and two-stream capacity router. No fitting."""
import ctypes as C
from pathlib import Path
import numpy as np,pandas as pd,lightgbm as lgb
from v9_source import load
from v10_source import ptr
from v11_source import classes
E=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('reason','<i4'),('native','<i4'),('y','<i4',(2,))],align=True);assert E.itemsize==40
NAMES=['R50_clock','R51_quality','R52_cash','R53_probe_union','R54_volume','R55_polarity','R56_capacity']
class OriginalEvents:
 def __init__(self,root):
  root=Path(root).resolve();self.e=load(root/'event_research.py',{'feature','policy'});self.c=load(root/'competitive.py',{'infer','ctx','rules','apply'});# apply calls ctx and rules in the same extracted source scope.
  cl=classes(root/'event_research.py',{'NativeModels','Actual'});self.nm=cl['NativeModels']();self.ac=cl['Actual']();self.H={};self.W={};self.P={};self.th={};self.nth={};self.lib=C.CDLL(str(root.parent/'v11_router.so'));self.merge=self.lib.merge_route;self.merge.restype=C.c_int;self.merge.argtypes=[C.c_int,C.c_int]+[C.c_void_p]*5+[C.c_double]+[C.c_void_p]*7+[C.c_int,C.c_void_p,C.c_void_p];self.pressure=self.lib.merge_pressure;self.pressure.restype=C.c_int;self.pressure.argtypes=[C.c_int,C.c_int]+[C.c_void_p]*5+[C.c_double]+[C.c_void_p]*7+[C.c_double,C.c_void_p,C.c_void_p]
  cal=pd.read_csv(root/'event_calibration.csv');c=pd.read_csv(root/'competitive_calibration.csv');
  for m in range(2,10):self.H[m]=[lgb.Booster(model_file=str(root/f'event_head_{m}_{k}.txt')) for k in range(7)]
  for mode in range(2):
   a=pd.read_csv(root.parent/'original_v10'/f'expanded_calibration_{mode}.csv')
   for m in range(1,10):
    self.nth[mode,m]=float(a[(a.month==m)&(a.model=='R40_coverage')].threshold.iloc[0]);self.th[mode,m]=np.full(12,np.nan) if m==1 else np.r_[cal[(cal.schedule==mode)&(cal.month==m)].set_index('model').reindex(NAMES[:5]).event_threshold.to_numpy(),c[(c.schedule==mode)&(c.month==m)].set_index('model').reindex(NAMES[5:])[['threshold_extreme','threshold_recovery','threshold_both']].to_numpy().ravel(),c[(c.schedule==mode)&(c.month==m)&(c.model=='R56_capacity')].pressure_penalty.to_numpy()];assert self.th[mode,m].shape==(12,)
    if m>1:self.W[mode,m]=tuple(np.load(root/f'event_actual_{mode}_{m}.npz')[k] for k in ('actual','perfect'));self.P[mode,m]=dict(np.load(root/f'polarity_{mode}_{m}.npz'))
 def static(self,m,reason,geo):
  n=len(reason);x=self.e['feature'](geo,reason);out=[];r=np.zeros(n,E);r['reason']=reason
  if m==1:
   p=(np.zeros((n,2),'f4'),np.zeros((n,2),'f4'),np.zeros((n,2),'f4'),np.zeros(n,'f4'))
  else:p=self.nm.pred(x,self.H[m]);
  win,mar,cash,cov=p;raw=np.column_stack([win[:,0],mar[:,0],cash[:,0],win[:,1],mar[:,1],cash[:,1],cov]);
  for mode in range(2):
   th=self.th[mode,m]
   if m==1:at=np.zeros((n,2,3),'f4');v=np.zeros((n,2),'f4');score=np.zeros((n,2),'f4');s=rs=ps=np.full(n,-1,'i1');sc=rc=pc=np.zeros(n,'f4');ctx=lookup=np.full(n,-1,'i4')
   else:
    w=self.W[mode,m];a=self.P[mode,m];at,v=self.ac.pred(x,w);s,sc,rs,rc=self.e['policy'](x,p,self.ac,w);si,score,ri=self.c['infer'](x,p,self.ac,w);np.testing.assert_array_equal(si,s);np.testing.assert_array_equal(ri,rs);ps,pc=self.c['apply'](x,r,s,score,rs,a['cut'],a['lookup']);ctx=self.c['ctx'](x,r,s,a['cut']);lookup=a['lookup'][ctx]
   out.append(np.column_stack([at.reshape(n,6),v,score,s,sc,rs,rc,ps,pc,np.broadcast_to(th,(n,12)),ctx,lookup]));assert out[-1].shape==(n,30)
  return np.column_stack([x,raw,*out])
 def route(self,a,e,base,sc,nth,es,score,th,use_native=True,pen=None):
  nn=np.empty(len(a),'i1');ee=np.empty(len(e),'i1');ar=[np.ascontiguousarray(k) for k in (a['f'],a['dt'],a['t'],base.astype('i1'),sc.astype('f4'))];er=[np.ascontiguousarray(k) for k in (e['f'],e['dt'],e['t'],es.astype('i1'),score.astype('f4'),e['reason'],np.asarray(th,'f8'))];args=[len(a),len(e),*(ptr(k) for k in ar),float(nth),*(ptr(k) for k in er)];n=self.merge(*args,int(use_native),ptr(nn),ptr(ee)) if pen is None else self.pressure(*args,float(pen),ptr(nn),ptr(ee));assert n==int((nn>=0).sum()+(ee>=0).sum());return nn,ee
 def policy(self,m,a,e,native,event,kind):
  out=[]
  for mode in range(2):
   ns=native[:,4*mode:4*mode+4];base=ns[:,0].astype('i1');parent=ns[:,1].astype('i1');sc=ns[:,2:4];es=event[:,6*mode:6*mode+6];th=self.th[mode,m];nth=self.nth[mode,m]
   if m==1:out.extend(([int(parent[-1])]*7) if kind==0 else [-1]*7);continue
   for k in range(7):
    if k<5:
     side=es[:,2] if k==3 else es[:,0];score=es[:,3] if k==3 else es[:,1];n1,e1=self.route(a,e,base,sc,nth,side,score,[th[k]]*3,k!=0)
    else:n1,e1=self.route(a,e,base,sc,nth,es[:,4],es[:,5],th[5+3*(k-5):8+3*(k-5)],pen=0. if k==5 else th[11])
    out.append(int(n1[-1] if kind==0 else e1[-1]))
  return np.array(out,'i4')
