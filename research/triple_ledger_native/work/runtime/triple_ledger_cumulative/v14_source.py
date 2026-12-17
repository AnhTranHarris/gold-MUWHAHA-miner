"""V14 immutable model inference, original router and maturity-gated source targets.
No fitting. Parent is V13's *parent* (R64/R61), R75 is a separate control, per original load().
"""
from pathlib import Path
import ctypes as C
import heapq,bisect
import numpy as np,pandas as pd
from v9_source import load
from v13_source import D
ROOT=Path(__file__).resolve().parent
WIDTH=417;POLICIES=16;TARGETS=40
CFG=[('R80_buy',0,1,0,False),('R81_sell',0,2,0,False),('R82_failure',1,3,0,False),('R83_shadow',2,3,1,False),('R84_joint',2,3,1,True),('R84_volume',2,3,1,True),('R84_cash',3,3,1,True),('R83_reserve',3,3,2,False)]
NAMES=[c[0] for c in CFG]
class OriginalV14:
 def __init__(self):
  self.root=ROOT/'original_v14';self.lib=C.CDLL(str(ROOT/'v14_router.so'));R=self.lib.route;R.restype=C.c_int;R.argtypes=[C.c_int]+[C.c_void_p]*9+[C.c_int,C.c_int,C.c_void_p];self.r=load(self.root/'research.py',{'basis','labels','shadow','elig','route'},dict(R=R));self.H={};self.th={};self.month=-1;self.byid={}
  c=pd.read_csv(self.root/'calibration.csv')
  for m in range(1,10):
   for mode in range(2):
    if m>=2:self.H[mode,m]=dict(np.load(self.root/f'heads_{mode}_{m}.npz'))
    a=c[(c.month==m)&(c.schedule==mode)];self.th[mode,m]=np.array([a[a.model==k][['buy','sell']].to_numpy()[0] for k in NAMES])
 def static(self,m,pop,mask,x):
  x=np.asarray(x,'f4').reshape(-1,72);mask=np.asarray(mask,'i4').reshape(-1);n=len(x);z=[self.r['basis'](x,mask,s) for s in (0,1)];cx=np.column_stack([np.ones(n,'f4'),np.tanh(x)]);out=[x,*z,cx]
  for mode in range(2):
   if m==1:out.append(np.zeros((n,33),'f4'));continue
   H=self.H[mode,m];raw=[];scores=[]
   for s in (0,1):
    pred=z[s]@H[f'{s}_global'];ac=z[s]@H[f'{s}_actual'];v=(z[s]@H[f'{s}_virtual'])[:,0];vir=np.clip(v,0,1);w=np.clip(pred[:,0],0,1);cash=np.tanh(pred[:,2]);margin=np.clip(pred[:,1],0,1);risk=np.clip(pred[:,3],0,1);quality=.68*w+.18*margin+.14*(.5+.5*cash);dual=.85*quality+.12*(.8*np.clip(ac[:,0],0,1)+.2*(.5+.5*np.tanh(ac[:,2])))+.03*vir;failure=.62*w+.20*margin+.14*(.5+.5*cash)-.04*risk;economic=.43*w+.19*margin+.38*(.5+.5*cash);raw.append(np.column_stack([pred,ac,v]));scores.append(np.column_stack([quality,failure,dual,economic,w]))
   cr=cx@H['shadow'];cost=np.clip(cr,0,3);cost=np.ascontiguousarray(.045*cost[:,0]+.035*cost[:,1],dtype='f4');out.append(np.column_stack([*scores,*raw,cr,cost]))
  ans=np.column_stack(out);assert ans.shape==(n,WIDTH) and np.isfinite(ans).all();return ans
 def batch(self,m,a,p,x):
  result=[]
  for mode in range(2):
   b=np.ascontiguousarray(p[:,mode],'i1');z=x[:,351+33*mode:384+33*mode].astype('f4');pr=z[:,:10].reshape(-1,2,5);cost=z[:,-1];o=[]
   for _,k,allow,comp,wide in CFG:
    o.append(b.copy() if m<=2 else self.r['route'](a,b,pr[:,:,k],cost,pr[:,:,4],self.th[mode,m][len(o)],allow,comp,wide))
   result.append(np.column_stack(o))
  return np.column_stack(result).astype('i4')
 def reset(self,m):
  self.month=m;self.slots=[[-1,-1,-1] for _ in range(16)];self.last=[-1]*16;self.full=[[],[]];self.full_dt=[[],[]];self.parent_ends=[[],[]]
 def policy(self,m,pop,mask,dt,t,d,f,x,p):
  if m!=self.month:self.reset(m)
  assert d not in self.byid and f==d+1
  out=[]
  for mode in range(2):
   parent=int(p[mode]);ends=self.parent_ends[mode]
   if parent>=0:
    while ends and ends[0]<dt:heapq.heappop(ends)
    # exact original shadow occupancy test: third accepted parent arrival.
    if len(ends)==2:self.full_dt[mode].append(dt);self.full[mode].append(d)
    heapq.heappush(ends,t+30000)
   z=x[351+33*mode:384+33*mode].astype('f4');pr=z[:10].reshape(2,5);cost=float(z[-1]);e=(int(bool(mask&63))+2*int(bool(mask>>6))) if pop==3 else None
   for i,(_,k,allow,comp,wide) in enumerate(CFG):
    if m<=2:out.append(parent);continue
    idx=8*mode+i;slot=self.slots[idx];free=[j for j in range(3) if slot[j]<dt];s=parent;th=self.th[mode,m][i];elig=e if e is not None else (3 if wide else 0)
    if not free or self.last[idx]==f:out.append(-1);continue
    penalty=cost*(1. if len(free)==1 else .35 if len(free)==2 else 0.) if comp else 0.
    if s<0:
     best=-1e30
     for side in range(2):
      if allow&(1<<side) and elig&(1<<side):
       score=float(pr[side,k])-penalty-th[side]
       if score>=0 and score>best:best=score;s=side
    elif comp==2 and len(free)==1 and float(pr[s,k])-penalty<th[s]-.08:s=-1
    if s<0:out.append(-1);continue
    if t-dt>2000:slot[free[0]]=dt+2000;out.append(-1);continue
    slot[free[0]]=t+30000;self.last[idx]=f;out.append(s)
  o=np.asarray(out,'i4');self.byid[d]=dict(m=m,pop=pop,mask=mask,dt=dt,t=t,p=p.copy(),o=o.copy(),y=None);return o
 def targets(self,pop,mask,y,o):
  a=np.zeros(1,D);a['valid']=y[0];a['y']=y[1:];v=np.full(36,np.nan);v[:2]=y[0],int(pop==3)
  for s in range(2):
   j=2+7*s;v[j]=int(pop==3 and bool((mask>>(6*s))&63));v[j+1:j+7]=self.r['labels'](a,s)[0]
  for mode in range(2):
   j=16+10*mode;side=o[8*mode+4];v[j:j+2]=[side==0,side==1]
   if side>=0:v[j+2+3*side:j+5+3*side]=self.r['labels'](a,side)[0,:3]
   ok=side>=0 and y[0]>0 and max(y[1:])>0 and y[1]!=y[2];v[j+8]=int(ok)
   if ok:v[j+9]=int(np.argmax(y[1:]))
  return v
 def teach(self,m,pop,mask,dt,t,d,teacher,kind,x,o,y):
  r=self.byid[d];assert r['m']==m and r['dt']==dt and r['t']==t and np.array_equal(o,r['o']);r['y']=y.copy()
  if kind==0:return self.targets(pop,mask,y,o)
  result=[]
  for mode in range(2):
   k=bisect.bisect_right(self.full_dt[mode],dt);val=0
   if k<len(self.full[mode]):
    row=self.byid[self.full[mode][k]]
    if row['dt']<=t+30000:
     assert row['y'] is not None,'future shadow path missing maturity'
     if row['y'][0]>0:val=int(row['y'][1+row['p'][mode]])
   result.extend([max(0.,np.arcsinh(val/100.)),float(val>0)])
  return np.asarray(result,'f8')
