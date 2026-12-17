"""V18 exact frozen source inference, original cohort/probe state and policy routing.
No fitting, no live execution or actual-account settlement authority.
"""
import ctypes as C, ast
from pathlib import Path
import numpy as np,pandas as pd,torch
from torch import nn
from v9_source import load
ROOT=Path(__file__).resolve().parent;SRC=ROOT/'original_v18'
torch.set_num_threads(1)
# 96+342+48+5+2+6+6+5+60+84 competitive=654
WIDTH=654;POLICIES=46;TARGETS=24
FIX=['R110_buy_path','R111_sell_path','R112_exclusive','R113_dominance','R114_paired','R115_coop'];COH=['R116_dualbook','R117_paired','R117_conservative','R118_neural_cohort','R118_cooperative'];PRO=['R119_fast','R119_slow','R119_multiscale','R119_transition','R119_coop'];COMP=['R120_morphology','R120_probe','R120_joint','R120_unified','R120_volume','R120_cash'];NAMES=FIX+['R115_unrestricted']+COH+PRO+COMP
# three score arms (42 values) per schedule -> 84
ptr=lambda a:a.ctypes.data
class Buffer:
 def __init__(self,cap=4096):self.n=0;self.cap=cap;self.dt=np.empty(cap,'i8');self.t=np.empty(cap,'i8');self.p=np.empty(cap,'i1');self.y=np.zeros((cap,3),'i4');self.keys=np.empty((cap,6),'i4');self.z=np.empty(cap,'f4');self.o=np.empty((5,cap),'i1');self.e=np.empty((5,cap,6),'f4');self.pro=np.empty((cap,6),'f4')
 def append(self,dt,t,p,k,z):
  i=self.n
  if i==self.cap:
   self.cap*=2
   for name,axis in [('dt',0),('t',0),('p',0),('y',0),('keys',0),('z',0),('o',1),('e',1),('pro',0)]:
    v=getattr(self,name);sh=list(v.shape);sh[axis]=self.cap;b=np.zeros(sh,v.dtype);sl=[slice(None)]*v.ndim;sl[axis]=slice(0,i);b[tuple(sl)]=v;setattr(self,name,b)
  self.dt[i]=dt;self.t[i]=t;self.p[i]=p;self.keys[i]=k;self.z[i]=z;self.n+=1;return i
class OriginalV18:
 def __init__(self):
  src=SRC/'research.py';self.r=load(src,{'targets','score','apply'});cl=next(n for n in ast.parse(src.read_text()).body if isinstance(n,ast.ClassDef) and n.name=='Model');scope={'nn':nn};exec(compile(ast.Module(body=[cl],type_ignores=[]),str(src),'exec'),scope);self.net={};self.norm={};self.c=load(SRC/'cohort_research.py',{'sign','pack'});self.coh=C.CDLL(str(ROOT/'v18_cohort_original.so'));self.coh.run_cohort.argtypes=[C.c_int]+[C.c_void_p]*6+[C.c_int]+[C.c_void_p]*3;self.coh.run_cohort.restype=None;self.pro=C.CDLL(str(ROOT/'v18_probe_original.so'));self.pro.probes.argtypes=[C.c_int]+[C.c_void_p]*6;self.pro.probes.restype=None;self.eng=C.CDLL(str(ROOT/'v18_engine.so'));self.eng.route.argtypes=[C.c_int]+[C.c_void_p]*5+[C.c_int,C.c_int,C.c_void_p];self.eng.route.restype=None
  for m in range(2,10):
   for s in range(2):
    # Archive hash is pinned, so numpy normalization members may be deserialized from this trusted source.
    d=torch.load(SRC/f'net_{m}_{s}.pt',map_location='cpu',weights_only=False);net=scope['Model'](342);net.load_state_dict(d['state']);net.eval();net.requires_grad_(False);self.net[m,s]=net;self.norm[m,s]=(d['mu'],d['sd'])
  self.th={};self.cth={};self.fb={};self.pth={};cal=pd.read_csv(SRC/'probe_calibration.csv')
  for m in range(1,10):
   c=pd.read_csv(SRC/f'calibration_{m}.csv');cc=pd.read_csv(SRC/f'comp_calibration_{m}.csv')
   for mode in range(2):
    self.th[mode,m]=c[c.schedule==mode].set_index('model').loc[FIX][['buy','sell']].to_numpy();v=cc[cc.schedule==mode].set_index('model').loc[COMP];self.cth[mode,m]=v[['buy','sell']].to_numpy();self.fb[mode,m]=v.fallback.to_numpy(bool);self.pth[mode,m]=cal[(cal.schedule==mode)&(cal.month==m)].set_index('model').loc[PRO][['buy','sell']].to_numpy()
  self.mem=C.CDLL(str(ROOT/'v18_memory.so'));P=C.c_void_p;I=C.c_int
  for name in ('cohort','probe'):
   f=getattr(self.mem,'v18_'+name+'_new');f.restype=P;f.argtypes=[];f=getattr(self.mem,'v18_'+name+'_free');f.argtypes=[P];f.restype=None
  self.mem.v18_cohort_step.argtypes=[P,I]+[P]*6+[I]+[P]*3;self.mem.v18_cohort_step.restype=I;self.mem.v18_probe_step.argtypes=[P,I]+[P]*6;self.mem.v18_probe_step.restype=I
  self.step=C.CDLL(str(ROOT/'v17_step.so')).v17_route_step;self.step.argtypes=[C.c_int64,C.c_int64,C.c_int8,P,P,I,I,P];self.step.restype=I;self.reset()
 def reset(self):
  if hasattr(self,'ch'):
   for h in self.ch.flat:self.mem.v18_cohort_free(int(h))
   self.mem.v18_probe_free(self.ph)
  self.ch=np.array([[self.mem.v18_cohort_new() for _ in range(5)] for _ in range(2)],dtype='uint64');self.ph=self.mem.v18_probe_new();self.buff=[Buffer(),Buffer()];self.all=Buffer();self.ids={};self.slots=np.full((2,6,3),-1,'i8');self.month=0
 def features(self,x,g,dt,pop):
  X=np.column_stack([x,np.arcsinh(g[:,:72]),np.arcsinh(g[:,72:156]),np.arcsinh(g[:,156:240]),(np.asarray(pop)[:,None]==np.arange(4)),np.sin(dt/86400000*2*np.pi),np.cos(dt/86400000*2*np.pi)]).astype('f4');return np.nan_to_num(X,copy=False,posinf=0,neginf=0).clip(-12,12)
 def keys(self,x,h,dt,pop):
  sign=self.c['sign'];pack=self.c['pack'];clock=(dt//14400000%6).astype('i4');a=sign(x[:,0]+x[:,1]);b=sign(x[:,20]+x[:,21]);c=sign(x[:,44]+x[:,45]);d=sign(x[:,60]+x[:,61]);e=sign(x[:,72]+x[:,73]);f=sign(x[:,88]+x[:,89]);spr=sign(x[:,2],.05);trend=sign(h[:,28]+h[:,29]);long=sign(h[:,56]+h[:,57]);vol=np.digitize(h[:,33],[.25,.5]).astype('i4');return np.ascontiguousarray(np.column_stack([np.zeros(len(dt),'i4'),pack((pop,4),(clock,6)),pack((a,3),(b,3),(c,3),(spr,3),(pop,4)),pack((trend,3),(long,3),(vol,3),(clock,6)),pack((e,3),(f,3),(a,3),(spr,3),(pop,4)),pack((b,3),(d,3),(trend,3),(vol,3),(pop,4))]),dtype='i4')
 def frozen(self,m,X):
  z=np.zeros((len(X),2,24),'f4')
  if m>1:
   with torch.inference_mode():
    for s in (0,1):
     mu,sd=self.norm[m,s];a=self.net[m,s](torch.from_numpy(np.clip((X-mu)/sd,-8,8)));a[:,:10]=a[:,:10].sigmoid();z[:,s]=a.numpy()
  return z,self.r['score'](z),2.0*z[:,:,5]+np.clip(z[:,:,15],-2,3)+.3*z[:,:,6]+.1*z[:,:,9]
 def composite(self,direct,qual,probe,ps):
  return np.ascontiguousarray([.70*direct+.30*qual[None,:],.65*direct+.35*probe[None,4:6],.65*direct+.20*qual[None,:]+.15*probe[None,4:6]+.10*np.array([ps[4],-ps[4]],'f4')[None,:]],'f4')
 def received(self,m,d,dt,t,pop,p,g,x):
  if m!=self.month:self.month=m;self.slots.fill(-1)
  x=np.asarray(x,'f4');g=np.asarray(g,'f4');X=self.features(x[None,:],g[None,:],np.array([dt],'i8'),np.array([pop],'i4'));z,sc,qual=self.frozen(m,X);sc=sc[0];qual=qual[0];keys=self.keys(x[None,:],g[None,156:240],np.array([dt],'i8'),np.array([pop],'i4'))[0];r=self.all;i=r.append(dt,t,-1,keys,sc[4]);rc=np.empty(2,'i8');assert self.mem.v18_probe_step(self.ph,i,*[ptr(a) for a in (r.dt,r.t,r.y,r.keys,r.pro,rc)]);probe=r.pro[i].copy();ps=np.r_[probe[:4],.65*probe[2]+.35*sc[4]].astype('f4');c=[-1,-1];ev=np.zeros((2,5,6),'f4');allout=[];co=[]
  for mode in (0,1):
   b=int(p[mode]);
   # R111 uses path score but its own SELL-only threshold, not R110's threshold.
   o=[int(self.r['apply'](np.array([b],'i1'),np.array([sc[k]]),self.th[mode,m][j])[0]) for j,k in enumerate((0,0,1,2,3,4))];o.append(int(sc[4]<0) if b>=0 and m>1 else b)
   if b>=0:
    r=self.buff[mode];j=r.append(dt,t,b,keys,sc[4]);c[mode]=j;rec=np.empty(3,'i8')
    for v in range(5):
     assert self.mem.v18_cohort_step(int(self.ch[mode,v]),j,*[ptr(a) for a in (r.dt,r.t,r.p,r.y,r.keys,r.z)],v,ptr(r.o[v]),ptr(r.e[v]),ptr(rec));o.append(int(r.o[v,j]));ev[mode,v]=r.e[v,j]
   else:o.extend([-1]*5)
   o.extend(int(self.r['apply'](np.array([b],'i1'),np.array([ps[k]]),self.pth[mode,m][k])[0]) for k in range(5));direct=g[1202+76*mode:1216+76*mode].reshape(7,2);comp=self.composite(direct,qual,probe,ps);co.append(comp.ravel())
   for k,(j,um) in enumerate([(0,0),(1,0),(2,0),(2,1),(2,0),(2,1)]):o.append(b if self.fb[mode,m][k] else self.step(dt,t,b,ptr(comp[j]),ptr(self.cth[mode,m][k]),um,3,ptr(self.slots[mode,k])))
   allout.extend(o)
  self.ids[d]=(i,*c);result=np.concatenate([x,X.ravel(),z.ravel(),sc,qual,keys,probe,ps,ev.ravel(),*co]).astype('f8');assert len(result)==WIDTH,(len(result),WIDTH);return result,np.asarray(allout,'i4')
 def teach(self,d,y):
  i,*c=self.ids[d];self.all.y[i]=y
  for mode,j in enumerate(c):
   if j>=0:self.buff[mode].y[j]=y
