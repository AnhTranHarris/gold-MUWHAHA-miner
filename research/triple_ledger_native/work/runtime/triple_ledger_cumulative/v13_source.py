"""Original V13 frozen heads and original compiled route; fitting is never called."""
from pathlib import Path
import ctypes as C
import numpy as np,pandas as pd
from v9_source import load
ROOT=Path(__file__).resolve().parent
D=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('mask','<i4'),('pop','<i4'),('idx','<i4'),('y','<i4',(2,)),('pad','<i4')],align=True)
WIDTH=264;TARGETS=44
CONFIG=[('R69_buy',0,1,0),('R70_sell',0,2,0),('R71_local',1,3,0),('R72_dual',2,3,0),('R73_neighbor',3,3,0),('R74_online',2,3,1),('R75_volume',2,3,0),('R76_cash',2,3,0)]
NAMES=[x[0] for x in CONFIG]+['R77_formation','R78_location','R79_location_cash']
class OriginalV13:
 def __init__(self):
  self.root=ROOT/'original_v13';self.lib=C.CDLL(str(ROOT/'v13_router.so'));R=self.lib.route;R.restype=C.c_int;R.argtypes=[C.c_int]+[C.c_void_p]*11+[C.c_int,C.c_int,C.c_void_p];self.r=load(self.root/'research.py',{'form','basis','targets','route'},dict(R=R,C=C));self.f=load(self.root/'formation.py',{'trial'},dict(form=self.r['form'],route=self.r['route']));self.H={};self.L={};self.th={};self.ft={};self.rows=[];self.byid={};self.month=-1;self.stream=[];self.streamlib=C.CDLL(str(ROOT/'v13_stream_router.so'));self._bind_stream()
  c=pd.read_csv(self.root/'calibration.csv');f=pd.read_csv(self.root/'formation_calibration.csv')
  for m in range(1,10):
   for mode in range(2):
    if m>=2:self.H[mode,m]=dict(np.load(self.root/f'heads_{mode}_{m}.npz'));self.L[mode,m]=dict(np.load(self.root/f'location_heads_{mode}_{m}.npz'))
    a=c[(c.month==m)&(c.schedule==mode)];b=f[(f.month==m)&(f.schedule==mode)];self.th[mode,m]=np.array([a[a.model==k][['buy_threshold','sell_threshold']].to_numpy()[0] for k in NAMES[:8]]);self.ft[mode,m]=np.array([b[b.model==k].sort_values(['side','formation']).threshold.to_numpy().reshape(2,3) for k in NAMES[8:]])
 def _bind_stream(self):
  P=C.c_void_p;I=C.c_int;L=C.c_int64;A=self.streamlib
  A.v13_router_new.argtypes=[I];A.v13_router_new.restype=P;A.v13_router_free.argtypes=[P];A.v13_router_free.restype=None
  A.v13_router_step.argtypes=[P,L,L,I,I,I,P,P,P,P,I];A.v13_router_step.restype=I;A.v13_router_mature.argtypes=[P,I,I,I,I];A.v13_router_mature.restype=I
 def reset_stream(self,m):
  for p in self.stream:self.streamlib.v13_router_free(p)
  self.stream=[]
  if m>=3:
   self.stream=[self.streamlib.v13_router_new(int(k==5)) for mode in range(2) for k in range(11)];assert all(self.stream)
 def incremental(self,m,pop,mask,dt,t,d,f,x,p):
  out=[];ptr=lambda a:a.ctypes.data
  for mode in range(2):
   z=x[224+20*mode:244+20*mode].astype('f4');pr=z[:16].reshape(2,8);loc=z[16:].reshape(2,2);w=np.ascontiguousarray(pr[:,4]);c=np.ascontiguousarray(pr[:,5]);ma=mask if pop==2 else 0
   for k,(_,j,allow,adapt) in enumerate(CONFIG):
    sc=np.ascontiguousarray(pr[:,j]);th=self.th[mode,m][k];out.append(self.streamlib.v13_router_step(self.stream[11*mode+k],dt,t,f,int(p[mode]),ma,ptr(sc),ptr(w),ptr(c),ptr(th),allow))
   for k in range(3):
    sc=loc[:,int(k!=0)].copy();th=np.zeros(2,'f8')
    for ss in range(2):
     form=int(self.r['form'](np.array([mask]),ss)[0]);
     if form<3:sc[ss]=sc[ss]-self.ft[mode,m][k,ss,form]
    sc=np.nan_to_num(sc,neginf=-1e10,posinf=1e10);out.append(self.streamlib.v13_router_step(self.stream[11*mode+8+k],dt,t,f,int(p[mode]),ma,ptr(sc),ptr(sc),ptr(sc),ptr(th),3))
  out=np.array(out,'i4');assert np.all(out>=-1);return out
 def static(self,m,pop,mask,x):
  mask=np.asarray(mask,'i4').reshape(-1);pop=np.asarray(pop,'i4').reshape(-1);x=np.asarray(x,'f4').reshape(-1,52);n=len(x);z=[self.r['basis'](x,mask,s) for s in (0,1)];out=[x,*z]
  for mode in range(2):
   if m==1:out.append(np.zeros((n,20),'f4'));continue
   H=self.H[mode,m];L=self.L[mode,m];p=[];loc=[]
   for s in (0,1):
    Z=z[s];g=Z@H[f'{s}_global_w'];local=g.copy();ff=self.r['form'](mask,s)
    for k in range(3):
     i=ff==k;local[i]=.45*g[i]+.55*(Z[i]@H[f'{s}_local'][k])
    ac=Z@H[f'{s}_actual'];v=np.clip(Z@H[f'{s}_virtual'],0,1);nei=Z@H[f'{s}_neighbor'];cov=np.clip(Z@H[f'{s}_coverage'],0,1)
    def quality(t):return .58*np.clip(t[:,0],0,1)+.20*np.clip(t[:,1],0,1)+.22*(.5+.5*np.tanh(t[:,2]))
    base=quality(g)*(.65+.35*cov);lc=quality(local)*(.65+.35*cov);dual=(.82*quality(local)+.14*quality(ac)+.04*v)*(.65+.35*cov);comp=(.90*quality(local)+.10*(.5+.5*np.tanh(nei)))*(.65+.35*cov)
    p.append(np.column_stack([base,lc,dual,comp,np.clip(local[:,0],0,1),local[:,2],cov,nei]));pn=Z@L[str(s)];rank=np.clip(.5+.5*pn[:,0],0,1)*.65+.35*np.clip(pn[:,1],0,1);a=np.column_stack([dual,.90*dual+.10*rank]);a[pop!=2]=0;loc.append(a)
   out.append(np.column_stack([*p,*loc]))
  a=np.column_stack(out);assert a.shape==(n,WIDTH) and np.isfinite(a).all();return a
 def arrays(self):
  rows=self.rows;a=np.zeros(len(rows),D);a['dt']=[r['dt'] for r in rows];a['t']=[r['t'] for r in rows];a['f']=[r['f'] for r in rows];a['pop']=[r['pop'] for r in rows];a['mask']=[r['mask'] for r in rows];a['valid']=[r['y'][0] if r['y'] is not None else 0 for r in rows];a['y']=[r['y'][1:3] if r['y'] is not None else [-100000,-100000] for r in rows];p=np.stack([r['p'] for r in rows]);x=np.stack([r['x'] for r in rows]);return a,p,x
 def batch(self,m,a,p,x):
  out=[]
  for mode in range(2):
   if m<=2:out.append(np.tile(p[:,mode,None],(1,11)));continue
   b=np.ascontiguousarray(p[:,mode],'i1');z=x[:,224+20*mode:244+20*mode].astype('f4');pr=z[:,:16].reshape(-1,2,8);loc=z[:,16:].reshape(-1,2,2);o=[]
   for k,(_,j,allow,adapt) in enumerate(CONFIG):o.append(self.r['route'](a,b,pr[:,:,j],pr[:,:,4],pr[:,:,5],self.th[mode,m][k],allow,adapt))
   for k in range(3):o.append(self.f['trial'](a,b,loc[:,:,int(k!=0)],self.ft[mode,m][k]))
   out.append(np.column_stack(o))
  return np.column_stack(out).astype('i4')
 def policy(self,m,pop,mask,dt,t,d,f,x,p):
  if m!=self.month:self.rows=[];self.month=m;self.reset_stream(m)
  assert d not in self.byid and f==d+1;r=dict(m=m,pop=pop,mask=mask,dt=dt,t=t,d=d,f=f,x=x.copy(),p=p.copy(),y=None);self.rows.append(r);self.byid[d]=r
  if m<=2:o=np.repeat(p,11).astype('i4')
  else:o=self.incremental(m,pop,mask,dt,t,d,f,x,p)
  r['o']=o.copy();return o
 def targets(self,pop,mask,y,near,o):
  a=np.zeros(1,D);a['y']=y[1:3];a['valid']=y[0];v=np.full(TARGETS,np.nan);strict=int(y[0]>0);new=int(pop==2);v[:2]=strict,new
  for s in range(2):
   i=2+9*s;eligible=int(new and bool((mask>>(3*s))&7));v[i:i+2]=strict*eligible,eligible
   if strict and eligible:
    v[i+2:i+7]=self.r['targets'](a,s)[0];n=near.reshape(4,2)[:,s];ok=n>-1000000
    if ok.any():v[i+7:i+9]=np.tanh((y[s+1]-n.max())/100.),((y[s+1]>n)&ok).sum()/ok.sum()
  for mode in range(2):
   sel=o[mode*11+3]
   for s in range(2):
    i=20+12*mode+6*s;ae=int(strict and sel==s);ve=int(strict and sel>=0 and max(y[1:3])>0 and y[1]!=y[2]);v[i]=ae;v[i+4]=ve
    if ae:v[i+1:i+4]=self.r['targets'](a,s)[0,:3]
    if ve:v[i+5]=int(np.argmax(y[1:3])==s)
  return v
 def teach(self,m,pop,mask,dt,t,d,teacher,x,o,y,near):
  r=self.byid[d];assert r['m']==m and r['dt']==dt and r['t']==t and np.array_equal(o,r['o'])
  if r['y'] is None and self.month==m:
   for a in self.stream:assert self.streamlib.v13_router_mature(a,r['f'],int(y[0]),int(y[1]),int(y[2]))
  r['y']=y.copy();r['teacher']=teacher;return self.targets(pop,mask,y,near,o)
