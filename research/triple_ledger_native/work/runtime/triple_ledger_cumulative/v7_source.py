"""Original V7 narrow and broad frozen inference. Historical fit drivers are never run."""
import ast, numpy as np,joblib
from pathlib import Path
from sklearn.metrics.pairwise import euclidean_distances
from r34_source import original_functions
class OriginalV7:
 def __init__(self,root):
  root=Path(root);self.h=joblib.load(root/'heads.joblib');self.b=joblib.load(root/'broad_heads.joblib');self.f=original_functions(root/'fit.py',{'basis','sidecols'});self.members=original_functions(root/'broad.py',{'memberships'});tree=ast.parse((root/'broad.py').read_text());cols=next(n for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='cols');exec(compile(ast.Module(body=[cols],type_ignores=[]),str(root/'broad.py'),'exec'),self.members);self.members['euclidean_distances']=euclidean_distances
  assert self.b['masses'].shape==(96,2,6)
 def calculate(self,raw,v6,geo):
  # Original fit.load: four V6 shadow advisors, each score/actual/virt, preserving original order.
  p=v6[:,443:455].astype('f4');s=v6[:,389:443].astype('f4');o=v6[:,460:524].astype('f4').reshape(-1,16,4);x=np.column_stack([p,s,geo,raw[:,21:29],*[o[:,i,1:4] for i in (10,6,14,11)]]).astype('f4');assert x.shape[1]==278
  n=len(x);p=np.zeros((n,14),'f4');s=np.where(o[:,10,0]>=0,o[:,10,0],o[:,10,1]>0).astype(int)
  for k in range(2):
   c,sc,model=self.h[f'actual{k}'];z=model.predict(self.f['basis'](x[:,c],sc));p[:,k]=np.clip(z[:,0],.01,.99);p[:,2+k]=z[:,1]
   c,sc,model=self.h[f'perfect{k}'];p[:,4+k]=np.clip(model.predict(self.f['basis'](x[:,c],sc)),.01,.99)
   ix=np.flatnonzero(s==k)
   if len(ix):
    sc,model=self.h[f'contrast{k}'];p[ix,6:8]=model.predict(self.f['basis'](x[ix],sc));p[ix,8:10]=np.column_stack([m.booster_.predict(x[ix],num_threads=1) for m in self.h[f'tree{k}']])
  p[:,10:14]=o[:,(10,6,14,11),1];b=self.b;idx,w=self.members['memberships'](x,b['sc'],b['km']);local=(b['masses'][idx]*w[:,:,None,None]).sum(1);g=b['glob'];q=np.zeros((n,14),'f4');bs=np.where(o[:,8,0]>=0,o[:,8,0],o[:,8,1]>0).astype(int)
  for k in range(2):
   z=local[:,k,:];q[:,k]=(z[:,1]+50*g[k,1]/g[k,0])/(z[:,0]+50);q[:,2+k]=(z[:,2]+50*g[k,2]/g[k,0])/(z[:,0]+50);q[:,4+k]=(z[:,4]+80*g[k,4]/g[k,3])/(z[:,3]+80);ix=np.flatnonzero(bs==k)
   if len(ix):q[ix,8:10]=np.column_stack([m.booster_.predict(x[ix],num_threads=1) for m in b['mods'][k]])
  for k in range(2):
   ix=np.flatnonzero(bs==k);q[ix,6]=q[ix,1-k]-q[ix,k];q[ix,7]=q[ix,3-k]-q[ix,2+k]
  q[:,10:14]=o[:,(8,10,14,11),1]
  # stable ordering of original four memberships; preserve original weights and prototype IDs
  order=np.argsort(idx,axis=1);idx=np.take_along_axis(idx,order,1);w=np.take_along_axis(w,order,1)
  out=np.column_stack((x,p,q,idx,w));assert out.shape==(n,314) and np.isfinite(out).all();return np.ascontiguousarray(out,dtype='f8')
