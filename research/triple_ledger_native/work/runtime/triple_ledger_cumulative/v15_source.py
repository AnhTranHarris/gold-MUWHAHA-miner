"""Source-exact V15 received topology, frozen heads, policy states and counterfactual targets.
Original predict uses loaded frozen heads, and historical state books are immutable. No fit or state refit.
"""
from pathlib import Path
import ctypes as C,bisect
import numpy as np,pandas as pd
from v9_source import load
from v13_source import D
ROOT=Path(__file__).resolve().parent
WIDTH=887;POLICIES=30;TARGETS=72
CFG=[('R85_buy',0,1,0,0),('R86_sell',0,2,0,0),('R87_failure',1,3,0,1),('R88_counter',2,3,1,1),('R88_cash',3,3,1,1),('R89_unified',2,3,2,2),('R89_volume',2,3,2,2),('R89_cash',3,3,2,2)]
CFG2=[('R90_state',0),('R91_cash',1),('R92_cohort',2),('R92_expanded',2)]
NAMES=[c[0] for c in CFG+CFG2]
class OriginalV15:
 def __init__(self):
  self.root=ROOT/'original_v15';self.lib=C.CDLL(str(ROOT/'v15_router.so'));route0=self.lib.route;route0.restype=C.c_int;route0.argtypes=[C.c_int]+[C.c_void_p]*8+[C.c_int,C.c_int,C.c_void_p];counter=self.lib.counter;counter.argtypes=[C.c_int]+[C.c_void_p]*7;counter.restype=None;S=self.lib.state_route;S.restype=C.c_int;S.argtypes=[C.c_int]+[C.c_void_p]*9+[C.c_int,C.c_void_p]
  self.r=load(self.root/'research.py',{'features','labels','ca','eligible','route','predict'},dict(route0=route0,counter=counter));self.s=load(self.root/'state_research.py',{'pressure','states','table','prices','cohort','groups','adjust','runroute'},dict(S=S,ca=self.r['ca']));self.H={};self.th={};self.fallback={};self.cost={};self.cohort={};self.month=-1;self.byid={}
  c=pd.read_csv(self.root/'calibration.csv');cs=pd.read_csv(self.root/'state_calibration.csv')
  for mode in range(2):
   costs=[];coh=[]
   for m in range(1,10):
    if m>=2:self.H[mode,m]=dict(np.load(self.root/f'heads_{mode}_{m}.npz'));self.cost[mode,m]=[self.s['prices'](costs,0),self.s['prices'](costs,1)];self.cohort[mode,m]=coh[-3:].copy()
    a=pd.concat([c[(c.month==m)&(c.schedule==mode)],cs[(cs.month==m)&(cs.schedule==mode)]]);self.th[mode,m]=np.array([a[a.model==k][['buy','sell']].to_numpy()[0] for k in NAMES]);self.fallback[mode,m]=np.array([a[a.model==k].fallback.iloc[0] for k in NAMES],bool)
    book=np.load(self.root/f'state_books_{mode}_{m}.npz');costs.append(book['cost']);coh.append(book['cohort'])
 def static(self,m,pop,mask,old,x,z):
  x=np.asarray(x,'f4').reshape(-1,72);z=np.asarray(z,'f4').reshape(-1,84);n=len(x);a=np.zeros(n,D);a['pop']=pop;a['mask']=mask;a['pad']=old;ii=np.arange(n);b=[self.r['features'](x,z,a,ii,s) for s in (0,1)];cx=np.column_stack([np.ones(n,'f4'),np.tanh(x),np.tanh(z)]);groups=np.column_stack([self.s['groups'](a,x,z,s) for s in (0,1)]);out=[x,z,*b,cx,groups]
  for mode in range(2):
   if m==1:out.append(np.zeros((n,113),'f4'));continue
   H=self.H[mode,m];pr,cost,_=self.r['predict'](a,x,z,[],H);raw=[np.column_stack([b[s]@H[f'global_{s}'],b[s]@H[f'actual_{s}'],b[s]@H[f'perfect_{s}']]) for s in (0,1)];craw=[cx@H[f'cost{k}'] for k in range(3)];adj=self.s['adjust'](a,x,z,pr[2],self.cohort[mode,m]);out.append(np.column_stack([pr.transpose(1,0,2).reshape(n,8),cost,*raw,*craw,adj,np.tile(self.cost[mode,m][0],(n,1)),np.tile(self.cost[mode,m][1],(n,1))]))
  ans=np.column_stack(out);assert ans.shape==(n,WIDTH) and np.isfinite(ans).all();return ans
 def batch(self,m,a,p,x):
  result=[];context=[]
  for mode in range(2):
   b=np.ascontiguousarray(p[:,mode],'i1');z=x[:,661+113*mode:774+113*mode].astype('f4');pr=z[:,:8].reshape(-1,4,2);cost=z[:,8:11];o=[];press=self.s['pressure'](a,b);free,state=self.s['states'](a,b);context.append(np.column_stack([free,state,press]))
   for _,k,allow,comp,kind in CFG:
    o.append(b.copy() if self.fallback[mode,m][len(o)] else self.r['route'](a,b,self.r['eligible'](a,kind),pr[:,k],cost,self.th[mode,m][len(o)],allow,comp))
   for _,k in CFG2:
    score=pr[:,2] if k==0 else pr[:,3] if k==1 else z[:,39:41];price=z[0,77:113] if k==1 else z[0,41:77];o.append(b.copy() if self.fallback[mode,m][len(o)] else self.s['runroute'](a,b,self.r['eligible'](a,1),score,price,press,self.th[mode,m][len(o)]))
   result.append(np.column_stack(o))
  return np.column_stack([*result,*context]).astype('i4')
 def reset(self,m):
  self.month=m;self.slots=[[-1,-1,-1] for _ in range(24)];self.last=[-1]*24;self.parent_slot=[[-1,-1,-1] for _ in range(2)];self.parent_last=[-1,-1];self.offer_ids=[[],[]];self.offer_dt=[[],[]]
 @staticmethod
 def occupancy(slot,dt):
  free=[j for j in range(3) if slot[j]<dt];rem=min((s-dt for s in slot if s>=dt),default=None);r=0 if rem is None else 1 if rem<5000 else 2 if rem<15000 else 3;return free,r
 def policy(self,m,pop,mask,old,dt,t,d,f,x,p):
  if m!=self.month:self.reset(m)
  assert d not in self.byid and f==d+1
  o=[];context=[];snap=[];a=np.zeros(1,D);a['pop']=pop;a['mask']=mask;a['pad']=old;e=[int(self.r['eligible'](a,k)[0]) for k in range(3)]
  for mode in range(2):
   parent=int(p[mode]);ps=self.parent_slot[mode];pl=self.parent_last[mode];pf,pr=self.occupancy(ps,dt);press=min(2,max(0,(len(self.offer_dt[mode])-bisect.bisect_left(self.offer_dt[mode],dt-90000))//3));state=((len(pf)-1)*4+pr)*3+press;context.extend([len(pf),state,press]);snap.append((ps.copy(),pl,len(self.offer_ids[mode])))
   if parent>=0:
    assert pf and f!=pl,'original fixed parent schedule exceeds capacity';ps[pf[0]]=t+30000;self.parent_last[mode]=f;self.offer_dt[mode].append(dt);self.offer_ids[mode].append(d)
   z=x[661+113*mode:774+113*mode].astype('f4');score=z[:8].reshape(4,2);cost=z[8:11]
   for i in range(12):
    if self.fallback[mode,m][i]:o.append(parent);continue
    idx=12*mode+i;slot=self.slots[idx];free,r=self.occupancy(slot,dt);nf=len(free);s=parent;th=self.th[mode,m][i]
    if not free or self.last[idx]==f:o.append(-1);continue
    if i<8:
     _,k,allow,comp,kind=CFG[i];pen=float(cost[nf-1]) if comp else 0.;sc=score[k];elig=e[kind]
     if s<0 or comp==2:
      cand=-1;best=0.
      for side in range(2):
       if allow&(1<<side) and elig&(1<<side):
        val=float(sc[side])-th[side]-pen
        if val>=best:best=val;cand=side
      if s<0:s=cand
      elif comp==2:
       val=float(sc[s])-th[s]-pen+.035
       if val<0:s=cand
       elif cand>=0 and best>val:s=cand
    else:
     k=CFG2[i-8][1];sc=score[2] if k==0 else score[3] if k==1 else z[39:41];state0=((nf-1)*4+r)*3+press;pen=float(z[(77 if k==1 else 41)+state0]);elig=e[1]
     if s<0:
      best=0.
      for side in range(2):
       if elig&(1<<side):
        val=float(sc[side])-th[side]-pen
        if val>=best:best=val;s=side
    if s<0:o.append(-1);continue
    if t-dt>2000:slot[free[0]]=dt+2000;o.append(-1);continue
    slot[free[0]]=t+30000;self.last[idx]=f;o.append(s)
  out=np.asarray([*o,*context],'i4');self.byid[d]=dict(m=m,pop=pop,mask=mask,old=old,dt=dt,t=t,p=p.copy(),o=out.copy(),snap=snap,y=None);return out
 def targets(self,pop,mask,old,y,o):
  a=np.zeros(1,D);a['valid']=y[0];a['y']=y[1:];a['pop']=pop;a['mask']=mask;a['pad']=old;ix=np.array([0]);v=np.full(62,np.nan);v[:2]=y[0],int(pop==3);e=self.r['eligible'](a,1)[0]
  for s in range(2):
   j=2+8*s;v[j]=int(bool(e&(1<<s)));v[j+1:j+8]=self.r['labels'](a,ix,s)[0]
  for mode in range(2):
   j=18+10*mode;side=o[12*mode+3];v[j:j+2]=[side==0,side==1]
   if side>=0:v[j+2+3*side:j+5+3*side]=self.r['labels'](a,ix,side)[0,:3]
   ok=side>=0 and y[0]>0 and max(y[1:])>0 and y[1]!=y[2];v[j+8]=int(ok)
   if ok:v[j+9]=int(np.argmax(y[1:]))
   side=o[12*mode+10];vi=side>=0 and y[0]>0 and max(y[1:])>0 and y[1]!=y[2]
   for s in range(2):
    k=38+mode*12+s*6;Y=y[1+s];ac=y[0]>0 and side==s;v[k:k+6]=[float(ac),float(ac and Y>0),float(ac)*np.arcsinh(Y/100),float(vi),float(vi and np.argmax(y[1:])==s),float(vi)*np.tanh((Y-y[2-s])/100)]
  return v
 def teach(self,m,pop,mask,old,dt,t,d,teacher,kind,x,o,y):
  r=self.byid[d];assert r['m']==m and r['dt']==dt and r['t']==t and np.array_equal(o,r['o']);r['y']=y.copy()
  if kind==0:return self.targets(pop,mask,old,y,o)
  ans=[]
  for mode in range(2):
   slots,last,k=r['snap'][mode];free,_=self.occupancy(slots,dt);nf=len(free);dy=dw=0;elig=r['p'][mode]<0 and nf>0 and t-dt<=2000 and d+1!=last
   if elig:
    yes=slots.copy();no=slots.copy();yes[free[0]]=t+30000;ly=d+1;ln=last
    for j in self.offer_ids[mode][k:]:
     z=self.byid[j]
     if z['dt']>dt+90000:break
     ay,_=self.occupancy(yes,z['dt']);an,_=self.occupancy(no,z['dt']);ay=ay if j+1!=ly else [];an=an if j+1!=ln else []
     if ay:yes[ay[0]]=z['t']+30000;ly=j+1
     if an:no[an[0]]=z['t']+30000;ln=j+1
     assert z['y'] is not None,'V15 premature counterfactual witness'
     if z['y'][0]:val=int(z['y'][1+z['p'][mode]]);diff=int(bool(an))-int(bool(ay));dy+=diff*val;dw+=diff*(val>0)
   ans.extend([nf,dy,dw,np.arcsinh(dy/100.),int(elig)])
  return np.asarray(ans,'f8')
