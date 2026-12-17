"""Source-exact model transfer to regenerated candidate/direction universe, bounded chronological engineering replay.
No archived entry schedule, hindsight side, historical executed receipt or future training label is read at inference.
"""
import os,sys,ast,ctypes as C,json,hashlib,time,pathlib,functools,copy,collections
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd,lightgbm as lgb
from scipy.stats import t as tdist
D=pathlib.Path(__file__).resolve().parent; W=pathlib.Path('/tmp/hg_integrated/models'); R=pathlib.Path('/tmp/hg_integrated/root'); RAW=pathlib.Path('/tmp/hg_entryfix/raw'); OFF=pathlib.Path('/tmp/hg_feedback/bridge')
os.environ.update(DDEI_WORK=str(W),H06_WORK=str(W),H06_RAW=str(RAW),DDEI_RAW=str(RAW))
sys.path.insert(0,str(W/'HFT09'));import run09 as M
U,A,G,S=M.U,M.A7,M.G,M.U.S7
ptr=lambda a:a.ctypes.data; P=C.c_void_p; I=C.c_int
# Reuse the exact V3 HFT inference functions, NOT its load() or month() frozen schedule.
def original_defs(path,names,env):
 t=ast.parse(path.read_text());nodes=[x for x in t.body if (isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in names) or (isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id in names for y in x.targets))];exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),env)
original_defs(D/'reference_precompute.py',{'TARGET','HORIZON','geometry','predict7'},globals())
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);OFFER=np.dtype([('decision','<i4'),('fill','<i4'),('parent','i1'),('scores','<f4',(7,2))]);
def cache_hft(q,f,s,m,dual=False,prepared=None):
 n=len(f); cs7=[];js7=[];ch7=[];cs9=[];js9=[];sc9=[];pr9=[];ma9=[];ac7=[];ps7=[];ct7=[];tr7=[]
 if m==1:return dict(off7=np.zeros(n+1,'i4'),j7=np.empty(0,'i4'),ch7=np.empty((0,4),'i1'),off9=np.zeros(n+1,'i4'),j9=np.empty(0,'i4'),score9=np.empty((0,13),'f4'),pred9=np.empty((0,13),'f4'),mask9=np.empty((0,13),'u1'))
 pre,mod,pm,m9=prepared if prepared is not None else (A.prefix(q),dict(np.load(A.D/f'model_{m}.npz')),dict(np.load(A.D/f'persist_model_{m}.npz')),dict(np.load(M.D/f'model_{m}.npz')))
 for lo in range(0,n,600):
  ff=f[lo:lo+600];ss=s[lo:lo+600];z=A.P.H.extract(q,ff,ss,False);i=z['i'];j=ff[i]+z['o'];x=z['x'];age=q['t'][j]-q['t'][ff[i]];mark=np.rint(x[:,0]*100).astype('i4');prev=np.where(ss[i]==0,q['b'][j-1]-q['a'][ff[i]]-2,q['b'][ff[i]]-q['a'][j-1]-2);bucket=np.where(age<4000,age//250,16+(age-4000)//500);first=np.r_[True,i[1:]!=i[:-1]] if len(i) else np.empty(0,bool);keep=first.copy()
  if len(i):
   keep[1:]|=bucket[1:]!=bucket[:-1]
   for a in [0,100,200,300,500]:keep[1:]|=(mark[1:]>=a)&(mark[:-1]<a)
  rows=np.flatnonzero(keep&(age<26250)&(mark>=49));ii=i[rows];jj=j[rows];cs7.append(np.bincount(ii,minlength=len(ff)).astype('i4'));js7.append(jj.astype('i4'));ch7.append(predict7(q,pre,x[rows],ss[ii],ff[ii],jj,mod,pm) if len(rows) else np.empty((0,4),'i1'))
  if dual and len(rows):
   xx=x[rows];sd=ss[ii];age0=q['t'][jj]-q['t'][ff[ii]];gr=2*sd+(xx[:,0]>0);zz=dict(x=xx,age=age0.astype('i4'),gr=gr,geo7=geometry(q,pre,ff[ii],sd,jj));tc=mod['teacher'];pp,rp=A.predict(zz,tc,mod['2_co'],mod['2_ref'],2);pp=A.apply(zz,pp,mod['2_tab']);persist=S.apply(zz,S.predict(zz,tc,pm['co']),pm['tab']);pp[:,:,1]=persist@np.array([.45,.35,.20],'f4');mk=np.rint(xx[:,0]*100).astype('i4');gain=pp[:,:,0]-pp[:,0:1,0];risk=.10*np.maximum(0,pp[:,:,4]);s0=np.minimum(gain,pp[:,:,0]-rp[:,None])-risk;s1=gain-risk
   ok=(TARGET[None,:]>=200)&(TARGET[None,:]>mk[:,None]+10)&(pp[:,:,3]>=.94)&(mk[:,None]>=50)&(age0[:,None]<26250)&(np.minimum(HORIZON[None,:],26500-age0[:,None])>=250)&(np.maximum(s0,s1)+.35001>=.30)
   r0,c0=np.nonzero(ok);ac7.append(c0.astype('i1'));ps7.append(np.column_stack([s0[r0,c0],s1[r0,c0],pp[r0,c0,1]]).astype('f4'));ct7.append(ok.sum(1).astype('i4'));tr7.append((np.sign(xx[:,24])*3+np.sign(xx[:,36])).astype('i1'))
  elif dual:ct7.append(np.empty(0,'i4'));tr7.append(np.empty(0,'i1'));ac7.append(np.empty(0,'i1'));ps7.append(np.empty((0,3),'f4'))
  cross=np.zeros(len(j),bool)
  for a in [200,215,300,315]:cross|=(mark>=a)&(prev<a)
  rr=np.flatnonzero(cross&(age<26500)&(mark>=100)&(mark<500));ii=i[rr];jj=j[rr];cs9.append(np.bincount(ii,minlength=len(ff)).astype('i4'));js9.append(jj.astype('i4'))
  if len(rr):
   y=M.U.scan(q,pre,ff[ii],ss[ii],jj,jj);p,a,t0=M.predict(y,m9['tc'],m9['co1'],m9['ac1'],m9['t1'],1)
   sc=a[:,:,0]-a[:,0:1,0]+.5*(a[:,:,2]-a[:,0:1,2])+.12*a[:,:,4]+.20*p[:,9:10]*np.maximum(0,t0[:,0:1]-5)*(M.TARGET[None,:]>=500)
   mask=(np.arange(13)[None,:]>0)&(a[:,:,5]>=.94)&(y['x'][:,0:1]>=1)&(y['x'][:,0:1]<5)&((M.TARGET[None,:]==0)|(M.TARGET[None,:]>y['x'][:,0:1]*100+10))&(p[:,9:10]>=.15)
   sc9.append(sc.astype('f4'));pr9.append(a[:,:,0].astype('f4'));ma9.append(mask.astype('u1'))
  else:sc9.append(np.empty((0,13),'f4'));pr9.append(np.empty((0,13),'f4'));ma9.append(np.empty((0,13),'u1'))
 out=dict(off7=np.r_[0,np.cumsum(np.concatenate(cs7),dtype='i4')],j7=np.concatenate(js7),ch7=np.concatenate(ch7),off9=np.r_[0,np.cumsum(np.concatenate(cs9),dtype='i4')],j9=np.concatenate(js9),score9=np.concatenate(sc9),pred9=np.concatenate(pr9),mask9=np.concatenate(ma9))

 if dual:out.update(h7off=np.r_[0,np.cumsum(np.concatenate(ct7),dtype='i4')],h7act=np.concatenate(ac7),h7trend=np.concatenate(tr7),h7pred=np.concatenate(ps7));assert len(out['h7off'])==len(out['j7'])+1
 return out

# LightGBM C API, one-row fast inference reuses model handles, no model refitting.
from lightgbm.basic import _LIB,_safe_call
class Fast:
 def __init__(self,path,leaf=False):
  self.boost=lgb.Booster(model_file=str(path));self.n=self.boost.num_feature();self.leaf=leaf;self.handle=C.c_void_p();self.len=C.c_int64();self.out=np.empty(self.boost.num_trees() if leaf else self.boost.num_model_per_iteration(),'f8');self.fn=_LIB.LGBM_BoosterPredictForMatSingleRowFast
  _safe_call(_LIB.LGBM_BoosterPredictForMatSingleRowFastInit(self.boost._handle,C.c_int(2 if leaf else 0),C.c_int(0),C.c_int(-1),C.c_int(0),C.c_int32(self.n),C.c_char_p(b'num_threads=1'),C.byref(self.handle)))
 def __call__(self,x):
  a=np.ascontiguousarray(x,'f4');assert len(a)==self.n,(len(a),self.n);_safe_call(self.fn(self.handle,C.c_void_p(ptr(a)),C.byref(self.len),C.c_void_p(ptr(self.out))));return self.out.copy()
 def check(self,x):
  p=self(x);y=self.boost.predict(x.reshape(1,-1),pred_leaf=self.leaf,num_threads=1).ravel();assert np.allclose(p,y,rtol=0,atol=1e-10)
 def __del__(self):
  if getattr(self,'handle',None):_LIB.LGBM_FastConfigFree(self.handle)

class Protection:
 def __init__(self,q,f,s,m):
  self.q=q;self.f=f;self.s=s;self.m=m;self.errors=[];self.calls=0;self.checked=set();n=len(f);self.off=np.zeros(n+1,'i4');self.j=np.empty(0,'i4');self.typ=np.empty(0,'i1');self.ep=np.zeros((n,5),'f4');self.weight=0.;self.buffer=0.;self.chain=np.full(108,1e9,'f4');self.cliff=None;self.release=None
  if m==1:return
  c=pd.read_csv(R/'plerci'/f'shock_cal_{m:02}.csv').iloc[0];self.weight=float(c.loss_weight);self.buffer=float(c.gap_buffer)
  self.head={};self.part={};self.tabs={}
  for role in range(4):
   for side in (0,1):
    b=R/'plerci'/f'shock_m{m:02}_r{role}_s{side}';self.head[role,side]=[Fast(str(b)+f'_head{i}.txt') for i in range(2)];self.part[role,side]=Fast(str(b)+'_partition.txt',True);self.tabs[role,side]=dict(np.load(str(b)+'_leaf.npz'))
  self.res=[Fast(R/'plerci_next'/f'm{m:02}_partition{k}.txt',True) for k in range(3)];self.restab=dict(np.load(R/'plerci_next'/f'm{m:02}_leaves.npz'))
  if m>=3:
   self.transitions=[Fast(R/'plerci_seq'/f'm{m:02}_transition{d}.txt') for d in range(3)];self.joint=[Fast(R/'plerci_seq'/f'm{m:02}_joint_head{k}.txt') for k in range(3)];self.chain=np.load(R/'plerci_seq'/f'chain_table_{m:02}.npz')['reserve'].copy()
  self.entry_models=[lgb.Booster(model_file=str(R/'plerci_capital'/f'entry_{m:02}_{k}.txt')) for k in ['u0','u1','u2','u3','gap']]
  ca=C.CDLL(str(R/'plerci_capital/cadence.so'));ca.cadence.argtypes=[P,P,P,I,P];self.ep=np.empty((n,5),'f4')
  for lo in range(0,n,10000):
   ff=f[lo:lo+10000];ss=s[lo:lo+10000];nn=len(ff);X=np.empty((nn,38),'f4');ix=np.ascontiguousarray(ff-1,'i4');ca.cadence(ptr(q),ptr(ix),ptr(ss),nn,ptr(X));self.ep[lo:lo+nn]=np.column_stack([z.predict(X,num_threads=1) for z in self.entry_models]).astype('f4')
  if m>=4:
   self.cliff=dict(np.load(R/'plerci_cliff'/f'model_{m:02}.npz'));env=dict(D=R/'plerci_release',np=np,pd=pd,lgb=lgb,json=json,tdist=tdist);original_defs(R/'plerci_release/model.py',{'H','IDX','Model'},env);original_defs(R/'plerci_release/capital_model.py',{'K','Capital'},env);self.cap=env['Capital'](min(m,5));self.IDX=env['IDX']
 def bind(self,q,f,s):
  self.q=q;self.f=f;self.s=s;n=len(f)
  e=C.CDLL(str(R/'plerci/shock.so'));g=C.CDLL(str(R/'early_e07/geometry.so'));se=C.CDLL(str(R/'plerci_seq/sequence.so'));ca=C.CDLL(str(R/'plerci_capital/cadence.so'));e.events.argtypes=[P,I,P,P,I,P,P,P];e.precontext.argtypes=[P,P,I,P];g.geom.argtypes=[P,I,P,P,I,P,P,P];se.prefix.argtypes=[P,P,P,I,P,P,P];ca.cadence.argtypes=[P,P,P,I,P]
  j=np.full((n,8),-1,'i4');t=np.full((n,8),-1,'i1');x=np.zeros((n,8,36),'f4');e.events(ptr(q),len(q),ptr(f),ptr(s),n,ptr(j),ptr(t),ptr(x));u=j>=0;self.off=np.r_[0,np.cumsum(u.sum(1),dtype='i4')];self.j=j[u];self.typ=t[u];self.x=x[u];self.i=np.repeat(np.arange(n,dtype='i4'),u.sum(1));nr=len(self.j);self.geo=np.empty((nr,24),'f4');g.geom(ptr(q),len(q),ptr(f),ptr(s),n,ptr(self.off),ptr(self.j),ptr(self.geo));self.pre=np.empty((n,18),'f4');e.precontext(ptr(q),ptr(f),n,ptr(self.pre));self.seq=np.empty((nr,42),'f4');se.prefix(ptr(q),ptr(f),ptr(s),n,ptr(self.off),ptr(self.j),ptr(self.seq));assert all(np.isfinite(v).all() for v in (self.x,self.geo,self.pre,self.seq))
 def pred(self,i,h,j,history):
  assert self.i[h]==i and self.j[h]==j
  now=self.q['t'][j];last=len(history);cad=np.array([last-np.searchsorted(history,now-w,'left') for w in [1000,3000,7000,14000]]+[min(30,(now-history[-1])*.001) if last else 30.],'f4');X=np.r_[self.x[h],self.geo[h],cad,self.pre[i]].astype('f4');role=3 if self.typ[h]>=6 else 0 if self.typ[h] in (0,5) else 1 if self.typ[h]==1 else 2;key=(role,int(self.s[i]));p=np.zeros(65,'f4')
  if key not in self.checked:
   for z in self.head[key]+[self.part[key]]+self.res:z.check(X)
   self.checked.add(key)
  p[:2]=[z(X)[0] for z in self.head[key]];leaf=self.part[key](X).astype(int);pr=np.zeros(46,'f4')
  for k,l in enumerate(leaf):pr+=self.tabs[key][str(k)][l]/len(leaf)
  p[2:48]=pr
  for k,z in enumerate(self.res):
   le=z(X).astype(int)
   for l,v in enumerate(le):p[48:60]+=self.restab[f'{k}_{l}'][v]/(3*len(le))
  if self.m>=3:
   X=np.r_[X,self.seq[h]].astype('f4');probs=np.zeros(16,'f4');branch={0:1.}
   for d,mdl in enumerate(self.transitions):
    nxt={}
    for code,v in branch.items():
     x=np.r_[X,np.float32(code)];a=mdl(x);probs[code]=v*a[0]
     if d==0:probs[15]=v*a[3]
     for k in range(2):
      child=code*2+1+k
      if d==2:probs[child]=v*a[k+1]
      else:nxt[child]=v*a[k+1]
    branch=nxt
   assert abs(probs.sum()-1)<1e-5
   Z=np.r_[X,probs];pred=[v(Z)[0] for v in self.joint];p[60:62]=pred[:2];p[62:65]=np.maximum(0,max(0,pred[2])+p[51:54]-p[51:54].mean())
  else:p[60:65]=p[[0,1,51,52,53]]
  assert np.isfinite(p).all();self.calls+=1;return p
 def release_cb(self,x):
  act=2 if x[41] else 1;x=x[self.IDX].astype('f4');return self.cap.choose(act,x,'cooperative')

