"""Original RANGE05 inference on source-qualified R64 anchors. No fitting.
Source code functions extracted verbatim; causal geometry and menus use original native scans.
"""
import ast, ctypes as C, pathlib, numpy as np, types
from v9_source import load
ROOT=pathlib.Path(__file__).resolve().parent
SRC=ROOT/'original_range05'; R=SRC/'HFT_RANGE05'; P=C.c_void_p; I=C.c_int
ptr=lambda x:x.ctypes.data
SUB=np.array([1+7*k+j for k in range(8) for j in [0,1,2,4,5]]+[81+12*k+j for k in range(4) for j in [0,1,2,5,8,9,10]]+[133,134,135,136,137,138,139,140],dtype=int)
PROJ=(np.random.default_rng(50505).standard_normal((234,64))/np.sqrt(234)).astype('f4')
AI=np.array([0,2,4,6,7,8,9,10,12,14,16,17,18,19,20]); LAT=[0,250,1000]
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]); WIDTH=161*2+234*2+78+70+72+40
class Source:
 def __init__(self):
  self.lib=C.CDLL(str(ROOT/'range05_original_scan.so'));self.lib.scan.argtypes=[P,I,P,I,P,P,P];self.lib.scan.restype=None
  self.menu=C.CDLL(str(ROOT/'range05_original_menu.so'));self.menu.requests.argtypes=[P,I,P,P,P,I,P,P];self.menu.requests.restype=None;self.menu.features.argtypes=[P,I,P,P,P,I,P];self.menu.features.restype=None
  self.geom=C.CDLL(str(ROOT/'indicator_original_range05.so'));self.geom.path.argtypes=[P,P,P,I,P];self.geom.bilateral.argtypes=[P,P,P,I,P,I,P];self.geom.books.argtypes=[P]*6+[I,P]
  self.basis=load(ROOT/'original_v12/research.py',{'basis'})['basis']
  self.r=load(R/'research.py',{'feat','predict','nominate','labels'},dict(PROJ=PROJ,A=15));self.h=load(R/'hierarchy.py',{'pack','forecast','target_values','select','label'},dict(R=types.SimpleNamespace(feat=self.r['feat'])))
  self.head={m:dict(np.load(R/f'fit_{m}.npz')) for m in range(2,10)};self.hier={m:dict(np.load(R/'hierarchy'/f'fit_{m}.npz')) for m in range(2,10)}
  self.pathhead={m:dict(np.load(ROOT/'original_v12'/f'path_heads_{m}.npz')) for m in range(2,10)}
 def scan(self,q,d):
  # The original RANGE03 scanner stops at i+1<n although it never reads q[i+1].
  # A duplicate last received quote is solely a buffer-boundary sentinel, never evaluated.
  q=np.ascontiguousarray(np.r_[q,q[-1:]]);f=np.ascontiguousarray(np.asarray(d,'i4')+1);n=len(f);dc=np.empty((n,2,80),'f4');x=np.empty((n,60),'f4');g=np.empty(n,'i4');self.lib.scan(ptr(q),len(q),ptr(f),n,ptr(dc),ptr(x),ptr(g));return dc,x,g
 def fast_state(self,q,d):
  # Original HFT_RANGE03/prepare.py requested all-zero orientation, but passed
  # ptr(np.zeros(...)) as a temporary. Keep the actual owner alive through C++.
  d=np.ascontiguousarray(d,'i4');n=len(d)
  aa=np.ascontiguousarray(np.column_stack([d,np.full(n,-1,'i4')]),'i4')
  fast=np.zeros((n,2,82),'f4');zero_side=np.zeros(n,'i1')
  self.menu.features(ptr(q),len(q),ptr(d),ptr(zero_side),ptr(aa),n,ptr(fast))
  return fast[:,0,4:]
 def geometry(self,q,d,pop,side,refs,month):
  d=np.asarray(d,'i4');n=len(d);t=q['t'];gap=np.ascontiguousarray(np.r_[0,np.cumsum(np.diff(t)>2000,dtype='i4')],'i4');ix=[];va=[]
  for w in [250,1000,3000]:
   j=np.maximum(0,np.searchsorted(t,t[d]-w,side='right')-1);valid=(t[j]<=t[d]-w)&(gap[j]==gap[d])&(t[d]-w-t[j]<=1500);ix.append(np.where(valid,j,d).astype('i4'));va.append(valid)
  ix=np.column_stack(ix);va=np.column_stack(va);u,inv=np.unique(np.r_[d,ix.ravel()],return_inverse=True);dc,x,g=self.scan(q,u);base=inv[:n];old=inv[n:].reshape(n,3);g0=g[base].copy();g0[pop==0]=0;assert np.all(g0[pop==1]>0)
  z=np.stack([self.basis(dc[base],x[base],g0,s) for s in [0,1]],1);lead=[]
  for s in [0,1]:
   previous=self.basis(dc,x,g,s)[:,SUB];delta=(z[:,s,SUB][:,None,:]-previous[old])*va[:,:,None];lead.append(np.column_stack([delta.reshape(n,-1),va,(t[d,None]-t[ix])/1000.]))
  lead=np.ascontiguousarray(np.stack(lead,1),'f4');path=np.zeros((n,70),'f4');co=np.zeros((n,72),'f4');self.geom.path(ptr(q),ptr(gap),ptr(d),n,ptr(path));refs=np.ascontiguousarray(refs,'i4');self.geom.bilateral(ptr(q),ptr(gap),ptr(refs),len(refs),ptr(d),n,ptr(co));fast=self.fast_state(q,d);adv=np.zeros(n,'f4') if month==1 else z[:,1]@self.pathhead[month]['1_exclusive']-z[:,0]@self.pathhead[month]['0_exclusive'];return dict(z=z,lead=lead,path=path,co=co,fast=fast,adv=adv,g=g0,s=np.asarray(side,'i1'))
 def targets(self,q,f):
  # Called only after the original 32s embargo. Original 15 contracts per side, 3 latency scenarios.
  t=q['t'];assert t[-1]>t[f]+32000;gap=np.r_[0,np.cumsum(np.diff(t)>2000,dtype='i4')];y=[];k=[];req=[]
  ff=np.array([f],'i4');timer=np.zeros(1,'i4')
  for s in [0,1]:
   sd=np.array([s],'i1');a=np.full((1,2),-1,'i4');r=np.empty((1,2,21),'i4');self.menu.requests(ptr(q),len(q),ptr(ff),ptr(sd),ptr(timer),1,ptr(a),ptr(r));r=r[0,0,AI];rt=np.where(r<0,t[f]+(-r-1),t[np.maximum(r,0)]);start=np.where(r<0,np.searchsorted(t,rt,side='right'),r+1);v=[];ok=[]
   for lat in LAT:
    e=np.maximum(start,np.searchsorted(t,rt+lat));ee=np.minimum(e,len(q)-1);cov=(e<len(q))&(gap[ee]==gap[f]);ok.append(cov&(t[ee]-t[f]<30000));v.append(q['b'][ee]-q['a'][f]-2 if s==0 else q['b'][f]-q['a'][ee]-2)
   y.append(np.stack(v,1));k.append(np.stack(ok,1));req.append(r)
  return np.array(y,'i4'),np.array(k,bool),np.array(req,'i4')
 def predictions_batch(self,a,m):
  # Original RANGE05 seven flat and six hierarchy policy proposals. Source month one has no head.
  if m==1:return np.full((len(a['s']),13,3),-1.,'f8')
  result=[];C0=self.head[m];H=self.hier[m];i=np.arange(len(a['s']))
  for kind,modes in {'current':['cash','teacher'],'phase':['cash','teacher'],'bilateral':['cash','teacher','competition']}.items():
   c={k:C0[f'{kind}_{k}'] for k in ['b0','b1','t0','t1']};p,t=self.r['predict'](a,c,kind)
   for mode in modes:
    name=f'{kind}_{mode}';j,sc=self.r['nominate'](a,p,t,mode);keep=sc>C0[name+'_threshold'][a['g'],a['s']];result.append(np.column_stack([j,sc,keep]).astype('f8'))
  for kind,modes in {'current':['value'],'bilateral':['value','teacher'],'memory':['value','teacher','probability']}.items():
   h=self.h['forecast'](a,{str(s):H[f'{kind}_{s}'] for s in [0,1]},kind);p,t=self.h['target_values'](a,m,'current' if kind=='current' else 'bilateral',C0)
   for mode in modes:
    name=f'hier_{kind}_{mode}';j,sc=self.h['select'](a,h,p,t,mode);keep=sc>H[name+'_threshold'][a['g'],a['s']];result.append(np.column_stack([j,sc,keep]).astype('f8'))
  return np.stack(result,axis=1)

 def proposal_batch(self,a,m):
  if m<=2:return np.full((len(a['s']),6,3),-1.,'f8')
  import lightgbm as lgb
  C0=self.head[m];p,t=self.h['target_values'](a,m,'bilateral',C0);u=p[:,:,:,:3].min(3)+.8*p[:,:,:,4]+.1*p[:,:,:,5]+.2*t;ac=u.argmax(2).astype('i2');n=len(a['s']);i=np.arange(n);xx=[];x=[]
  # Same action-dependent source expressions as original proposals.prepare, without future labels.
  for s in (0,1):
   j=ac[:,s];v=p[i,s,j];prob=t[i,s,j];base=np.column_stack([np.ones(n),a['z'][:,s][:,SUB],np.tanh(a['fast'][:,::3]),a['s']==s,np.eye(4,dtype='f4')[a['g']],np.tanh(a['adv']),np.eye(15,dtype='f4')[j],v,np.tanh(u[i,s,j]),prob,np.tanh(u[i,s,j]-u[i,1-s,ac[:,1-s]])]).astype('f4');x.append(base)
   path=a['path'].reshape(-1,7,10).copy();co=a['co'].reshape(-1,6,2,6);bk=a['books'].reshape(-1,4,2,5)
   if s:path[:,:,[0,1,6]]*=-1;path[:,:,[4,5]]=path[:,:,[5,4]];co=co[:,:,[1,0]];bk=bk[:,:,[1,0]]
   xx.append(np.column_stack([base,np.tanh(a['lead'][:,s,::5]),np.tanh(path.reshape(n,70)[:,::2]),np.tanh(co.reshape(n,72)[:,::2]),np.tanh(bk.reshape(n,40))]).astype('f4'))
  a0=dict(ac=ac,x=np.stack(x,1),xx=np.stack(xx,1));O=R/'proposals';c=dict(np.load(O/f'fit_{m}.npz'));src=load(O.parent/'proposals.py',{'score','nom'});result=[]
  if not hasattr(self,'nonlinear'):self.nonlinear={}
  if m not in self.nonlinear:self.nonlinear[m]=[[lgb.Booster(model_file=str(O/f'nonlinear_{m}_{s}_{ci}.txt')) for ci in (0,1)] for s in (0,1)]
  for kind in ('current','temporal','nonlinear'):
   models=self.nonlinear[m] if kind=='nonlinear' else [c[f'{kind}{s}'] for s in (0,1)];pv=src['score'](a0,models,kind)
   for pen in (0,.75):
    name=f'proposal_{kind}'+('_loss' if pen else '_cash');j,sc=src['nom'](a0,pv,pen);keep=sc>c[name+'_threshold'][a['g'],a['s']];result.append(np.column_stack([j,sc,keep]).astype('f8'))
  return np.stack(result,axis=1)

 def predictions(self,a,m):
  assert len(a['s'])==1
  return self.predictions_batch(a,m)[0]
 def proposal(self,a,m):
  assert len(a['s'])==1
  return self.proposal_batch(a,m)[0]

 def frame(self,q,d,pop,side,refs,month,books):
  a=self.geometry(q,np.array([d],'i4'),np.array([pop],'i4'),np.array([side],'i1'),refs,month);a['books']=books.reshape(1,40);x=np.concatenate([a[k].ravel() for k in ['z','lead','fast','path','co','books','adv']]).astype('f4');assert len(x)==WIDTH+1
  p=np.vstack([self.predictions(a,month),self.proposal(a,month)]);assert p.shape==(19,3)
  return x,p,a
