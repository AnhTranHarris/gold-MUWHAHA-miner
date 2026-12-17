"""Original V16 frozen inference, exact compiled admission/branch routines.
No fitting, threshold selection, or new live authority. Input is explicit source offer union.
"""
import ctypes as C
from pathlib import Path
import numpy as np,pandas as pd,lightgbm as lgb
from v9_source import load
ROOT=Path(__file__).resolve().parent; RATE=[.8413,.805011]
CFG=[('R93_buy',0,1),('R94_sell',0,2),('R93_94_both',0,3),('R95_buy',1,1),('R95_sell',1,2),('R95_direct',1,3),('R95_tree',2,3),('R96_books',3,3),('R97_joint',3,3),('R97_volume',3,3),('R97_cash',4,3)]
CONFIG=[('R98_policy_value',0,0,0),('R99_unified',1,0,0),('R100_cooperative',0,0,1),('R100_volume',0,0,1),('R100_cash',1,1,0)]
NAMES=[x[0] for x in CFG+CONFIG]; WIDTH=790; POLICIES=32; TARGETS=22
class OriginalV16:
 def __init__(self):
  self.root=ROOT/'original_v16';self.lib=C.CDLL(str(ROOT/'v16_competition.so'));lib=self.lib
  for k,n in [('counter',6),('policy_counter',10)]:fn=getattr(lib,k);fn.argtypes=[C.c_int]+[C.c_void_p]*n;fn.restype=None
  lib.route.argtypes=[C.c_int]+[C.c_void_p]*6+[C.c_int,C.c_int,C.c_void_p];lib.route.restype=C.c_int
  lib.unified_route.argtypes=[C.c_int]+[C.c_void_p]*6+[C.c_int,C.c_void_p];lib.unified_route.restype=C.c_int
  rng=np.random.default_rng(1624);A=rng.normal(0,.15,(158,48)).astype('f4');phase=rng.uniform(-np.pi,np.pi,48).astype('f4')
  self.r=load(self.root/'research.py',{'basis','statefeat','sample','counter','history','route','correction'},dict(A=A,phase=phase,lib=lib));self.s=load(self.root/'policy_research.py',{'record','uroute'},dict(lib=lib,basis=self.r['basis'],statefeat=self.r['statefeat'],sample=self.r['sample']));self.H={};self.J={};self.trees={};self.th={};self.fb={}
  c=pd.concat([pd.read_csv(self.root/'calibration.csv'),pd.read_csv(self.root/'policy_calibration.csv')]);
  for mode in range(2):
   for m in range(1,10):
    a=c[(c.month==m)&(c.schedule==mode)].set_index('model').loc[NAMES];self.th[mode,m]=a[['buy','sell']].to_numpy();self.fb[mode,m]=a.fallback.to_numpy(bool)
    if m<2:continue
    H=dict(np.load(self.root/f'heads_{mode}_{m}.npz'));assert np.array_equal(A,H['projection']) and np.array_equal(phase,H['phase']);self.H[mode,m]=H;self.J[mode,m]=dict(np.load(self.root/f'policy_heads_{mode}_{m}.npz'))
    for s in range(2):self.trees[mode,m,s]=lgb.Booster(model_file=str(self.root/f'tree{s}_{mode}_{m}.txt'))
  self.rows=[];self.ids={};self.month=0
 def static(self,m,x,mask,p):
  a={'x':np.asarray(x,'f4').reshape(-1,140),'mask':np.asarray(mask,'i4').reshape(-1,2)};p=np.asarray(p,'i1').reshape(-1,2);n=len(p);B=[self.r['basis'](a,s) for s in range(2)];out=[a['x'],*B]
  for mode in range(2):
   c=np.zeros((n,2),'f4');sc=np.zeros((n,4,7,2),'f4');pol=np.zeros((n,2,7,2),'f4')
   if m>1:
    H=self.H[mode,m];J=self.J[mode,m];rt=RATE[mode];j=np.flatnonzero(p[:,mode]<0)
    for s in range(2):
     b=B[s];d=b@H[f'corr{s}'];c[:,s]=d[:,0]+3*d[:,1];ac=b@H[f'actual{s}'];vi=np.clip((b@H[f'virtual{s}'])[:,0],0,1);ap=b@J[f'actual{s}'];vp=np.clip((b@J[f'virtual{s}'])[:,0],0,1)
     for st in range(7):
      F=self.r['statefeat'](b,st);g=F[j]@H[f'direct{s}'];quality=g[:,0]+4*(g[:,1]-rt*g[:,2])-.15*g[:,3];sc[j,0,st,s]=quality
      if len(j):sc[j,1,st,s]=self.trees[mode,m,s].predict(F[j],num_threads=1)
      sc[j,2,st,s]=quality+.30*(np.clip(ac[j,1],0,1)-rt)+.12*np.clip(ac[j,0],-2,8)+.25*(vi[j]-.5);sc[j,3,st,s]=g[:,0]+.3*(g[:,1]-rt*g[:,2])-.1*g[:,3];g=F@J[f'direct{s}'];quality=g[:,0]+4*(g[:,1]-rt*g[:,2])-.15*g[:,3];pol[:,0,st,s]=quality+.25*(np.clip(ap[:,1],0,1)-rt)+.10*np.clip(ap[:,0],-2,8)+.20*(vp-.5);pol[:,1,st,s]=g[:,0]+.25*(g[:,1]-rt*g[:,2])-.15*g[:,3]
   out.extend([c,sc.reshape(n,56),pol.reshape(n,28)])
  z=np.column_stack(out);assert z.shape==(n,WIDTH) and np.isfinite(z).all();return z
 def batch(self,m,a,Z):
  n=len(Z);out=[]
  for mode in range(2):
   p=np.ascontiguousarray(a['p'][:,mode],'i1');z=Z[:,618+86*mode:704+86*mode].astype('f4');c=z[:,:2];sc=z[:,2:58].reshape(n,4,7,2);pol=z[:,58:].reshape(n,2,7,2);th=self.th[mode,m];fb=self.fb[mode,m];o=[]
   for i,(name,k,allow) in enumerate(CFG):
    if fb[i]:r=p.copy()
    elif k==0:r=self.r['correction'](a,p,c,th[i],allow)
    else:r=self.r['route'](a,o[2] if name=='R97_joint' else p,sc[:,k-1],th[i],allow,0 if name in ('R97_joint','R97_cash') else 1)
    o.append(r)
   for i,(_,um,kind,correct) in enumerate(CONFIG,11):o.append(p.copy() if fb[i] else self.s['uroute'](a,o[2] if correct else p,pol[:,kind],th[i],um))
   out.extend(o)
  return np.column_stack(out).astype('i4')
 def policy(self,m,d,dt,t,mask,p,x):
  if self.month!=m:self.rows=[];self.ids={};self.month=m
  self.ids[d]=len(self.rows);self.rows.append(dict(d=d,dt=dt,t=t,mask=mask.copy(),p=p.copy(),x=x.copy(),y=np.array([0,-2147483648,-2147483648,-1,-1],'i4'),mature=False));a,Z=self.arrays();return self.batch(m,a,Z)[-1]
 def arrays(self):
  r=self.rows;a={k:np.ascontiguousarray([v[k] for v in r],dt) for k,dt in [('dt','i8'),('t','i8'),('mask','i4'),('p','i1'),('y','i4')]};a['f']=np.array([v['d']+1 for v in r],'i4');Z=np.array([v['x'] for v in r],'f4');a['x']=Z[:,:140];return a,Z
 def branch(self,m,a,Z,mode):
  p=np.ascontiguousarray(a['p'][:,mode],'i1');n=len(p);z=Z[:,618+86*mode:704+86*mode].astype('f4');sc=np.ascontiguousarray(z[:,2:58].reshape(n,4,7,2)[:,2]);th=self.th[mode,m][9].copy()
  if self.fb[mode,m][9]:sc.fill(0);th[:]=np.inf
  fixed,st=self.r['counter'](a,p);out=np.zeros((n,4),'f4');st2=np.empty(n,'i4');chosen=np.empty(n,'i1');v=[a['dt'],a['t'],p,a['mask'],sc,np.asarray(th,'f8'),a['y'],out,st2,chosen];self.lib.policy_counter(n,*[b.ctypes.data for b in v]);return np.column_stack([fixed,st,out,st2,chosen])
 def teach(self,m,d,kind,y):
  j=self.ids[d];r=self.rows[j];r['y']=y.copy();r['mature']=True
  if kind==0:return None
  assert all(z['mature'] for z in self.rows[j:] if z['dt']<=r['dt']+90000),'V16 branch premature witness'
  a,Z=self.arrays();return np.concatenate([self.branch(m,a,Z,mode)[j] for mode in range(2)])
