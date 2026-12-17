"""Incremental protected V16 frozen routing and matured counterfactual labels."""
import bisect,ctypes as C
import numpy as np
from v16_frozen_domain import FrozenV16Domain,original_frozen_mask
from v16_source import ROOT,CFG,CONFIG
P=C.c_void_p;I=C.c_int;L=C.c_int64
ptr=lambda a:a.ctypes.data
class StreamingV16(FrozenV16Domain):
 def __init__(self):
  super().__init__();self.core=C.CDLL(str(ROOT/'v16_stream_core.so'));self.core.v16_step.argtypes=[P,L,L,I,P,P,P,I,I,I];self.core.v16_step.restype=I;self.core.v16_parent_step.argtypes=[P,L,L,I];self.core.v16_parent_step.restype=None;self.core.v16_branch.argtypes=[I]+[P]*10;self.core.v16_branch.restype=None
 def reset(self,m):
  self.month=m;self.rows=[];self.ids={};self.times=[];self.slots=np.full((2,16,3),-1,'i8');self.fixed=np.full((2,3),-1,'i8');self.pc=self.fixed.copy()
 def policy(self,m,d,dt,t,mask,p,x):
  return self.step_legacy(m,d,dt,t,original_frozen_mask(mask),p,x)
 def step_legacy(self,m,d,dt,t,mask,p,x):
  if self.month!=m:self.reset(m)
  if d in self.ids or (self.times and dt<self.times[-1]):raise ValueError('V16 order')
  mask=np.ascontiguousarray(mask,'i4');p=np.ascontiguousarray(p,'i1');z=np.ascontiguousarray(x,'f4');out=np.empty((2,16),'i4');pre=np.stack([self.fixed.copy(),self.pc.copy()]);branch_scores=[]
  for mode in range(2):
   v=z[618+86*mode:704+86*mode];c=v[:2];sc=v[2:58].reshape(4,7,2);pol=v[58:].reshape(2,7,2);th=np.ascontiguousarray(self.th[mode,m]);fb=self.fb[mode,m];o=out[mode];base=int(p[mode])
   def step(i,pa,score,allow,source,um):return self.core.v16_step(ptr(self.slots[mode,i]),dt,t,pa,ptr(mask),ptr(score),ptr(th[i]),allow,source,um)
   for i,(name,k,allow) in enumerate(CFG):
    if fb[i]:o[i]=base
    elif k==0:o[i]=1-base if base>=0 and allow&(1<<(1-base)) and c[1-base]>th[i,1-base] else base
    else:o[i]=step(i,int(o[2]) if name=='R97_joint' else base,sc[k-1],allow,int(name not in ('R97_joint','R97_cash')),0)
   for i,(_,um,kind,correct) in enumerate(CONFIG,11):o[i]=base if fb[i] else step(i,int(o[2]) if correct else base,pol[kind],3,int(um==0),um)
   score=sc[2].copy();bth=th[9].copy()
   if fb[9]:score.fill(0);bth[:]=np.inf
   self.core.v16_parent_step(ptr(self.fixed[mode]),dt,t,base);self.core.v16_step(ptr(self.pc[mode]),dt,t,base,ptr(mask),ptr(score),ptr(bth),3,1,0);branch_scores.append(score)
  self.ids[d]=len(self.rows);self.times.append(dt);self.rows.append(dict(d=d,dt=dt,t=t,mask=mask.copy(),p=p.copy(),x=x.copy(),y=np.array([0,-2147483648,-2147483648,-1,-1],'i4'),mature=False,pre=pre,branch=np.array(branch_scores,'f4')));return out.ravel()
 def teach(self,m,d,kind,y):
  j=self.ids[d];r=self.rows[j];r['y']=y.copy();r['mature']=True
  if kind==0:return None
  end=bisect.bisect_right(self.times,r['dt']+90000);rows=self.rows[j:end];assert all(z['mature'] for z in rows),'V16 branch premature witness'
  a={k:np.ascontiguousarray([v[k] for v in rows],dt) for k,dt in [('dt','i8'),('t','i8'),('mask','i4'),('p','i1'),('y','i4')]};out=np.empty((2,11),'f8')
  for mode in range(2):
   p=np.ascontiguousarray(a['p'][:,mode]);sc=np.ascontiguousarray([v['branch'][mode] for v in rows],'f4');th=self.th[mode,m][9].copy()
   if self.fb[mode,m][9]:th[:]=np.inf
   v=[a['dt'],a['t'],p,a['mask'],sc,th,a['y'],r['pre'][0,mode],r['pre'][1,mode],out[mode]];self.core.v16_branch(len(rows),*[ptr(b) for b in v])
  return out.ravel()
