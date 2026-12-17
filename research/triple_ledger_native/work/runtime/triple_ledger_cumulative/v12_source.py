"""V12 immutable original source formula/teacher and causal policy bindings.
No model fit; month-history calculations operate only on already received, matured rows.
Historical peer/hierarchy calibration must not be replaced by fabricated priors.
"""
import ctypes as C
from pathlib import Path
import numpy as np
from v9_source import load
ROOT=Path(__file__).resolve().parent
NAMES=('parent','R57_buy','R58_sell','R59_formation','R60_dual','R61_competing','R62_streaming','R63_first_passage','R64_exclusive','R65_path_ensemble','R66_peer_deferral','R67_hierarchical','R68_agreement','raw_independent')
WIDTH=631
class OriginalV12:
 def __init__(self,root=ROOT/'original_v12'):
  self.root=Path(root);self.lib=C.CDLL(str(ROOT/'v12_router.so'));self.F=self.lib.adapt;self.F.restype=C.c_int;self.F.argtypes=[C.c_int]+[C.c_void_p]*10
  self.r=load(self.root/'research.py',{'basis','quality','adv','scorepack','apply','adaptive','targ','calc'},dict(F=self.F,C=C))
  self.p=load(self.root/'path_research.py',{'target','pscore','choose_peer'})
  self.c=load(self.root/'cooperate.py',{'ctx_features','aggregate_hist','hierarchical','basis_meta'})
  self.head={};self.cal={};self.path={};self.pcal={};self.meta={}
  for m in range(2,10):
   self.path[m]=dict(np.load(self.root/f'path_heads_{m}.npz'))
   for mode in range(2):
    self.head[mode,m]=dict(np.load(self.root/f'heads_{mode}_{m}.npz'));self.meta[mode,m]=np.load(self.root/f'meta_{mode}_{m}.npz')['weights']
    if m>=3:
     self.cal[mode,m]=dict(np.load(self.root/f'cal_{mode}_{m}.npz'));self.pcal[mode,m]=dict(np.load(self.root/f'path_cal_{mode}_{m}.npz'))
  self.rows={};self.received_months=set();self.peer_cache={};self.hier_cache={};self.meta_cache={}
 def static(self,m,g,dc,x):
  dc=np.asarray(dc,'f4').reshape(-1,2,80);x=np.asarray(x,'f4').reshape(-1,60);g=np.asarray(g,'i4').reshape(-1);n=len(g);Z=[self.r['basis'](dc,x,g,s) for s in (0,1)];out=[dc.reshape(n,160),x,*Z]
  for mode in range(2):
   if m==1:out.append(np.zeros((n,34),'f4'));continue
   H=self.head[mode,m];pred=[]
   for s in (0,1):
    z=Z[s];pr=z@H[f'{s}_probe'];local=pr.copy()
    for k in range(4):
     j=g==k;local[j]=.45*pr[j]+.55*(z[j]@H[f'{s}_local'][k])
    ap=z@H[f'{s}_actual'];vp=np.clip(z@H[f'{s}_virtual'],0,1);pred.append((pr,local,ap,vp))
   sc,prob=self.r['scorepack'](pred);out.append(np.column_stack([*pred[0],*pred[1],sc,prob]))
  if m==1:out.append(np.zeros((n,21),'f4'))
  else:
   H=self.path[m];p=[Z[s]@H[f'{s}_path'] for s in (0,1)];e=[Z[s]@H[f'{s}_exclusive'] for s in (0,1)];s0=self.p['pscore'](p[1])-self.p['pscore'](p[0]);s1=e[1]-e[0];out.append(np.column_stack([p[0],e[0],p[1],e[1],s0,s1,.65*s0+.35*s1]))
  a=np.column_stack(out);assert a.shape==(n,WIDTH) and np.isfinite(a).all();return a
 def fields(self,x,mode):
  z=x[542+34*mode:576+34*mode];return z[28:32].astype('f4'),z[32:34].astype('f4'),x[-3:].astype('f4')
 @staticmethod
 def parent_side(p,mode):return int(p[5] if mode==0 else p[8])
 @staticmethod
 def peer_sides(p,mode):return p[7*mode+np.array([0,1,4,5,6])].astype('i1')
 def prev_rows(self,m,mode,years=1):
  # Source history is per month; retain strict original 32s month-end embargo.
  H=[]
  for mm in range(max(1,m-years),m):
   rows=[r for r in self.rows.values() if r['month']==mm]
   if not rows:return []
   end=max(r['dt'] for r in rows);valid=[r for r in rows if r['t']+32000<end and r['label'] is not None and self.parent_side(r['parent'],mode)>=0]
   if valid:H.append(valid)
   else:return []
  return H
 def arrays(self,rows,mode):
  Y=np.stack([r['label'][1:3] for r in rows]).astype('i4');V=np.array([r['label'][0] for r in rows],'i4');G=np.array([r['g'] for r in rows],'i4');S=np.array([self.parent_side(r['parent'],mode) for r in rows],'i1');return Y,V,G,S
 def peer_table(self,m,mode):
  key=(m,mode)
  if key in self.peer_cache:return self.peer_cache[key]
  H=self.prev_rows(m,mode)
  if not H:return None
  h=H[-1];Y,V,G,S=self.arrays(h,mode);old=np.stack([self.fields(r['x'],mode)[2] for r in h]);peers=np.stack([self.peer_sides(r['parent'],mode) for r in h]);_,records=self.p['choose_peer']((Y,V,G,S,old,peers),np.empty(0,'i4'),np.empty(0,'i1'),np.empty((0,5),'i1'),np.empty((0,3),'f4'));self.peer_cache[key]={(k,s):(h,th) for k,s,h,th,*_ in records};return self.peer_cache[key]
 def prior_peer(self,m,mode,g,base,p,sc):
  tab=self.peer_table(m,mode)
  if tab is None:return -3
  h,th=tab[g,base];return 1-base if h>=0 and self.peer_sides(p,mode)[h]==1-base and sc[0]*(1-2*base)>th else base
 def meta_basis(self,mode,r,o):
  base=self.parent_side(r['parent'],mode);fl=np.asarray(o[1:11],dtype='i1')!=base;ss=np.array([r['dt']//21600000%4],'i4');vol=np.array([r['x'][160+50]],'f4');g=np.array([r['g']],'i4');Z=self.c['basis_meta'](g,ss,vol,fl[None,:]);return ss,vol,fl[None,:],Z
 def meta_pred(self,m,mode,r,o):
  if m==1 or np.any(np.asarray(o[1:11])<0):return None
  _,_,_,Z=self.meta_basis(mode,r,o);base=self.parent_side(r['parent'],mode);p=Z@self.meta[mode,m][base];return float((.7*p[:,0]+.3*p[:,1]).astype('f4')[0])
 def hierarchy_table(self,m,mode):
  key=(m,mode)
  if key in self.hier_cache:return self.hier_cache[key]
  H=self.prev_rows(m,mode,3)
  if not H:return None
  hist=[]
  for rows in H:
   # Missing historical mechanism output is not a no-flip observation.
   if any(np.any(a['out'][14*mode+1:14*mode+11]<0) for a in rows):return None
   Y,V,G,S=self.arrays(rows,mode);parts=[self.meta_basis(mode,a,a['out'][14*mode:14*mode+14]) for a in rows];SS,VOL,FL,Z0=[np.concatenate(a) for a in zip(*parts)];hist.append((Y,V,G,S,SS,VOL,FL,Z0))
  if not hist:return None
  _,rec=self.c['hierarchical'](hist,np.empty(0,'i4'),np.empty(0,'i1'),np.empty(0,'i4'),np.empty(0,'f4'),np.empty((0,10),bool));cuts=np.quantile(self.c['aggregate_hist'](hist)[5],[1/3,2/3]);tab={(k,s,j,a):h for k,s,j,a,h,*_ in rec};self.hier_cache[key]=(cuts,tab);return self.hier_cache[key]
 def hierarchy(self,m,mode,r,o):
  base=self.parent_side(r['parent'],mode)
  if np.any(np.asarray(o[1:11])<0):return -3
  H=self.hierarchy_table(m,mode)
  if H is None:return -3
  ss,vol,fl,Z=self.meta_basis(mode,r,o);cuts,tab=H;k=(r['g'],base,int(ss[0]),int(np.searchsorted(cuts,vol[0])));h=tab.get(k,-1);return 1-base if h>=0 and fl[0,h] else base
 def agreement_table(self,m,mode):
  key=(m,mode)
  if key in self.meta_cache:return self.meta_cache[key]
  H=self.prev_rows(m,mode)
  if not H:return None
  rows=H[-1];pred=[self.meta_pred(m-1,mode,a,a['out'][14*mode:14*mode+14]) for a in rows]
  if any(v is None for v in pred):return None
  pred=np.asarray(pred,'f4');Y,V,G,S=self.arrays(rows,mode);table=np.full((4,2),np.inf)
  for k in range(4):
   for a in (0,1):
    j=(G==k)&(S==a)&(V>0);p=pred[j];u=Y[j,a];b=Y[j,1-a];dw=(b>0).astype(int)-(u>0);dcash=b-u;best=(0,0);th=np.inf
    if len(p)>=100:
     for th0 in np.unique(np.r_[0,np.quantile(p,[.5,.7,.85,.95,.99])]):
      z=p>max(0,th0);wn=int(dw[z].sum());ca=int(dcash[z].sum(dtype='i8'))
      if z.sum()>=25 and wn>=0 and ca>=0 and (wn,ca)>best:best=(wn,ca);th=max(0,th0)
    table[k,a]=th
  self.meta_cache[key]=table;return table
 def agreement(self,m,mode,r,o):
  base=self.parent_side(r['parent'],mode)
  if m<=2:return base
  p=self.meta_pred(m,mode,r,o);tab=self.agreement_table(m,mode)
  if p is None or tab is None:return -3
  return 1-base if p>tab[r['g'],base] and np.any(np.asarray(o[1:11])!=base) else base
 def streaming(self,m,mode,r,base):
  # Exact native original C++ adapt; use only observations known at decision ordinal.
  previous=[a for a in self.rows.values() if a['month']==m and self.parent_side(a['parent'],mode)>=0];rows=previous+[r];n=len(rows);g=np.array([a['g'] for a in rows],'i4');b=np.array([self.parent_side(a['parent'],mode) for a in rows],'i1');sc=np.stack([self.fields(a['x'],mode)[0] for a in rows]);pr=np.stack([self.fields(a['x'],mode)[1] for a in rows]);tb=self.cal[mode,m]['R61_competing'];Y=np.full((n,2),-100000,'i4');V=np.zeros(n,'i4')
  for i,a in enumerate(previous):
   if a['label'] is not None and a['teacher']<=r['decision']:Y[i]=a['label'][1:3];V[i]=a['label'][0]
  dt=np.array([a['dt'] for a in rows],'i8');t=np.array([a['t'] for a in rows],'i8');f=np.array([a['decision']+1 for a in rows],'i4');return int(self.r['adaptive'](b,sc,g,tb,pr,Y,V,dt,t,f,[])[-1])
 def policy(self,m,g,dt,t,d,fill,x,p):
  assert d not in self.rows and fill==d+1;self.received_months.add(m);r=dict(month=m,g=g,dt=dt,t=t,decision=d,x=x.copy(),parent=p.copy(),label=None,teacher=-1)
  result=[]
  for mode in range(2):
   base=self.parent_side(p,mode);o=np.full(14,base,'i4');sc,pr,ps=self.fields(x,mode)
   if base<0:result.extend(o);continue
   if m>=2:o[13]=int(sc[0]>0)
   if m>=3:
    for k,name in enumerate(NAMES[1:6],1):o[k]=self.r['apply'](np.array([base],'i1'),sc[None,:],np.array([g],'i4'),self.cal[mode,m][name])[0]
    o[6]=self.streaming(m,mode,r,base)
    for k,name in enumerate(NAMES[7:10],7):o[k]=self.r['apply'](np.array([base],'i1'),ps[None,:],np.array([g],'i4'),self.pcal[mode,m][name])[0]
    o[10]=self.prior_peer(m,mode,g,base,p,ps)
   if m>=2:o[11]=self.hierarchy(m,mode,r,o);o[12]=self.agreement(m,mode,r,o)
   result.extend(o)
  r['out']=np.asarray(result,'i4');self.rows[d]=r;return r['out']
 def teach(self,m,g,dt,t,d,teacher,x,p,o,y):
  r=self.rows[d];assert r['label'] is None and r['month']==m and r['g']==g and r['dt']==dt and r['t']==t;assert np.array_equal(r['x'],x) and np.array_equal(r['parent'],p) and np.array_equal(r['out'],o);r['label']=y.copy();r['teacher']=teacher;return self.targets(p,y)

 def targets(self,p,y):
  # Source research.py and path_research.py original target expressions, with explicit population gates.
  z=np.full(46,np.nan,'f8');strict=int(y[0]>0);Y=y[1:3].reshape(1,2);L=y[3:].reshape(1,2,6);exclusive=int(strict and ((Y>0).sum(1)==1)[0]);z[:2]=strict,exclusive
  for mode in range(2):z[30+8*mode:32+8*mode]=0;z[35+8*mode]=0
  if not strict:return z
  z[2:12]=np.concatenate([self.r['targ'](Y,s).ravel() for s in (0,1)]);z[12:28]=np.concatenate([self.p['target'](Y,L,s).ravel() for s in (0,1)])
  if exclusive:z[28:30]=(Y[0]>0).astype('f4')
  for mode in range(2):
   base=self.parent_side(p,mode);i=30+8*mode
   if base<0:continue
   z[i+base]=1;ay=Y[:,base];z[i+2:i+5]=np.column_stack([ay>0,np.arcsinh(ay/100.),ay>20]).astype('f4')[0]
   if Y.max()>0 and Y[0,0]!=Y[0,1]:z[i+5]=1;z[i+6:i+8]=np.array([Y.argmax(1)[0]==s for s in (0,1)],'f4')
  return z
