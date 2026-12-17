"""Widened chronological reference study: conditional five-state paths + soft bridge + learned regime residual.
Exact source quote-path outcomes, not native or actual fills; all prior months contribute.
"""
from temporal_data import *
from bridge import kernel,marginal_reference,marginals,solve_soft_ipfp,CENTER,S,T
from scipy.linalg import solve
from scipy.special import expit
M=C.CDLL(str(D/'temporal_markov.so')).temporal_markov
M.argtypes=[C.c_void_p]*4+[C.c_int,C.c_int,C.c_void_p];M.restype=C.c_int
T32=np.asarray(T,dtype='i4')
def markov(start,K):
 p=np.zeros((3,4,5),'f8')
 assert M(start.ctypes.data,K.ctypes.data,CENTER.ctypes.data,T32.ctypes.data,len(T),S,p.ctypes.data)==0
 np.testing.assert_allclose(p.sum(-1),1,atol=1e-8)
 return p
def simple(p):
 # bounded probability simplex projection, all mutually exclusive states remain represented
 a=np.maximum(p,1e-6);return a/a.sum(-1,keepdims=True)
def feature(g,c,t):
 hour=t/3600000%24
 return np.column_stack([g,np.log1p(c[:,1]),np.log1p(c[:,2]),c[:,3]/c[:,2],c[:,4],c[:,5]/120,np.sin(hour*np.pi/12),np.cos(hour*np.pi/12)])
def read(m):
 z=dict(np.load(D/f'temporal_m{m:02}.npz'));z['cls']=z.pop('teacher')[:,:,:,:,0].astype('i1');z['X']=feature(z['geometry'],z['context'],z['clock']).astype('f4');return z
def state_y(z):
 return np.eye(5,dtype='f4')[z['cls']].reshape(len(z['cls']),-1)
def dir_y(z):
 cash=z['cash'];end=cash[:,:,:,1];peak=cash[:,:,:,0]
 # paired reference direction labels, with ties explicit (class 2)
 def side(x):return np.where(x[:,0]>x[:,1],0,np.where(x[:,0]<x[:,1],1,2))
 return np.concatenate([np.eye(3,dtype='f4')[side(end)].reshape(len(end),-1),np.eye(3,dtype='f4')[side(peak)].reshape(len(peak),-1)],1)
def transform(x,mu,sd,W0,b):
 x=np.clip((x-mu)/sd,-6,6).astype('f4')
 # Multi-scale random Fourier map and saturated features, fixed seed.
 return np.column_stack([np.ones(len(x),'f4'),x,np.tanh(x),np.cos(x@W0+b)*np.sqrt(2/W0.shape[1])]).astype('f4')
def fit_prior(z):
 g=z['group'];Y=state_y(z);Yd=dir_y(z);raw=np.zeros((45,120),'f8');ct=np.bincount(g,minlength=45);glob=Y.mean(0)
 rawd=np.zeros((45,24),'f8');gd=Yd.mean(0)
 for k in range(45):
  a=g==k;raw[k]=(Y[a].sum(0)+64*glob)/(ct[k]+64);rawd[k]=(Yd[a].sum(0)+64*gd)/(ct[k]+64)
 # True hierarchical shrinkage for sparse regimes, never discard observations.
 mu=z['X'].mean(0);sd=np.maximum(z['X'].std(0),.05)
 rng=np.random.default_rng(55104);V=rng.normal(size=(len(mu),96)).astype('f4') / np.sqrt(len(mu));V[:,48:]*=2
 b=rng.uniform(0,2*np.pi,96).astype('f4')
 k=1+2*len(mu)+96;gram=np.zeros((k,k),'f8');cross=np.zeros((k,144),'f8')
 for a in range(0,len(g),12000):
  ix=slice(a,a+12000);Z=transform(z['X'][ix],mu,sd,V,b)
  R=np.column_stack([Y[ix]-raw[g[ix]],Yd[ix]-rawd[g[ix]]]).astype('f4')
  gram+=Z.T@Z;cross+=Z.T@R
 reg=np.full(k,48.);reg[0]=1.;coef=solve(gram+np.diag(reg),cross,assume_a='pos')
 bridge=np.zeros((45,2,3,4,5),'f8');quality=[]
 for gid in range(45):
  ix=np.flatnonzero(g==gid)
  if len(ix)<64:ix=np.arange(len(g))
  for s in (0,1):
   p,K=kernel(np.median(z['context'][ix],axis=0),s,True)
   target=marginals(z['stage'][ix,s],np.ones(len(ix)),marginal_reference(p,K),32)
   J,e,it,r=solve_soft_ipfp(p,K,target,anchors=(5,15,20,25,30))
   quality.append([gid,s,e,it,r]);bridge[gid,s]=markov(p,J) if e<2e-6 else raw[gid].reshape(2,3,4,5)[s]
 return dict(group=raw,group_direction=rawd,mu=mu,sd=sd,V=V,b=b,coef=coef,bridge=bridge,quality=np.array(quality))
def predict(model,X,g):
 out=[]
 for i in range(0,len(X),12000):
  x=X[i:i+12000];gg=g[i:i+12000];z=transform(x,model['mu'],model['sd'],model['V'],model['b'])@model['coef']
  ctx=simple((model['group'][gg]+z[:,:120]).reshape(-1,2,3,4,5))
  direct=model['group'][gg].reshape(-1,2,3,4,5)
  bridge=model['bridge'][gg]
  direc=simple((model['group_direction'][gg]+z[:,120:]).reshape(-1,2,4,3))
  out.append((direct.astype('f4'),ctx.astype('f4'),bridge.astype('f4'),direc.astype('f4')))
 return [np.concatenate([c[k] for c in out]) for k in range(4)]
def fit_reliability(history):
 # Learn the incremental bridge residual coefficient on genuinely prior OOF forecasts.
 # Pool per head then shrink each regime to global skill; constrained stable interpolation.
 shape=(2,3,4,5);num=np.zeros((45,*shape));den=np.zeros_like(num);n=np.zeros(45)
 for p in history:
  g=p['group'];d=p['bridge']-p['direct'];err=np.eye(5,dtype='f4')[p['cls']]-p['context']
  for k in np.unique(g):
   ix=g==k;num[k]+=(d[ix]*err[ix]).sum(0);den[k]+=(d[ix]**2).sum(0);n[k]+=ix.sum()
 glob=np.clip(num.sum(0)/(den.sum(0)+8),0,1)
 return np.clip((num+8*glob)/(den+8),0,1)
def merge(prev):return {key:np.concatenate([z[key] for z in prev]) for key in ('group','cls','X','cash','context','stage')}
def grade(z,p):
 Y=np.eye(5,dtype='f4')[z['cls']]
 # Joint categorical Brier and destructive/recovery/target event Brier.
 out={}
 for name,v in p.items():
  if name=='direction':continue
  a=[v[...,1]+v[...,4],v[...,3],v[...,2]+v[...,3]+v[...,4]]
  real=[Y[...,1]+Y[...,4],Y[...,3],Y[...,2]+Y[...,3]+Y[...,4]]
  b=[float(np.mean((x-y)**2)) for x,y in zip(a,real)]
  out[name]=dict(joint_brier=float(np.mean(np.sum((v-Y)**2,axis=-1))),event_brier=b,mean_brier=float(np.mean(b)),by_horizon=[float(np.mean((v[:,:,:,h]-Y[:,:,:,h])**2)) for h in range(4)])
 return out
def run():
 prev=[read(1)];history=[];results=[]
 for m in (2,3,4):
  z=read(m);model=fit_prior(merge(prev));d,c,b,di=predict(model,z['X'],z['group'])
  w=fit_reliability(history) if history else np.zeros((45,2,3,4,5));mix=simple(c+w[z['group']]*(b-d)).astype('f4')
  grade_data=grade(z,dict(direct=d,bridge=b,geometry=c,adaptive_bridge=mix))
  q=model['quality']
  r=dict(month=m,train=sum(len(p['group']) for p in prev),test=len(z['group']),metrics=grade_data,bridge_solved=int((q[:,2]<2e-6).sum()),bridge_solves=len(q),max_gradient=float(q[:,2].max()),weight_mean=float(w.mean()),reference_only=True)
  results.append(r);(D/'temporal_reference_results.json').write_text(json.dumps(results,indent=2))
  np.savez_compressed(D/f'temporal_model_m{m:02}.npz',**model,reliability=w)
  p=dict(group=z['group'],cls=z['cls'],direct=d,context=c,bridge=b)
  np.savez_compressed(D/f'temporal_prediction_m{m:02}.npz',**p,adaptive=mix,direction=di,fill=z['fill'])
  history.append(p);prev.append(z);print(json.dumps(r),flush=True)
if __name__=='__main__':run()
