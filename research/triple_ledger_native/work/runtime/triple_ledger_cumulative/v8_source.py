"""Original prior-month frozen V8 head/robustness/opportunity inference; no fitting."""
from pathlib import Path
import numpy as np,pandas as pd,joblib
from r34_source import original_functions
class OriginalV8:
 def __init__(self,root):
  self.root=Path(root);self.fit=original_functions(self.root/'fit.py',{'basis','pred'});self.phi=original_functions(self.root/'robust.py',{'phi'})['phi'];self.opp=original_functions(self.root/'opportunity.py',{'calc','schedule'});self.H={};self.R={};self.O={};self.th={}
  self.cols=np.array([24*w+12*s+j for w in range(8) for s in range(2) for j in (0,1,3,5,6,9)])
  for mode in (0,1):
   cal=pd.read_csv(self.root/f'opportunity_training_{mode}.csv')
   for m in range(1,10):
    self.H[mode,m]=None if m==1 else joblib.load(self.root/f'heads_{mode}_{m}.joblib');self.R[mode,m]=dict(np.load(self.root/f'robust_{mode}_{m}.npz',allow_pickle=False));self.O[mode,m]=np.load(self.root/f'opportunity_{mode}_{m}.npz',allow_pickle=False)['coef'];self.th[mode,m]=cal[cal.month==m].threshold.to_numpy();assert self.O[mode,m].shape==(447,8)
 def heads(self,x,s,H):
  p=np.zeros((len(s),12),'f4')
  if H is None:return p
  for side in (0,1):
   i=np.flatnonzero(s==side)
   # Original pred's formulas; skip empty side arrays for scalar received-row inference.
   if len(i):
    for j,tag in [(0,'raw'),(3,'joint')]:
     c,sc,m=H[tag+str(side)];p[i,j:j+3]=m.predict(self.fit['basis'](x[i][:,c],sc))
   c,sc,m=H['actual'+str(side)];p[:,6+2*side:8+2*side]=m.predict(self.fit['basis'](x[:,c],sc));c,sc,m=H['perfect'+str(side)];p[:,10+side]=m.predict(self.fit['basis'](x[:,c],sc))
  p[:,:2]=np.clip(p[:,:2],0,1);p[:,3:5]=np.clip(p[:,3:5],0,1);return p
 def calculate(self,m,v6,v7,geo):
  m=int(m);assert 1<=m<=9;n=len(v6);out=[];p=v6[:,443:455].astype('f4');parent=v7[:,314:410].astype('f4').reshape(-1,24,4);a=np.zeros(n,dtype=[('p','<f4',(12,))]);a['p']=p
  for mode in (0,1):
   b=parent[:,12*mode+3];h=v7[:,278+14*mode:292+14*mode].astype('f4');s=np.where(b[:,0]>=0,b[:,0],b[:,1]>0).astype('i4');x=np.column_stack([geo,v7[:,66:258][:,self.cols],p[:,1:3],h,b[:,1],b[:,2],b[:,3]]).astype('f4');assert x.shape[1]==187
   z=self.phi(x);pred=self.heads(x,s,self.H[mode,m]);rob=np.zeros((n,4),'f4');
   for side,k in ((0,'buy'),(1,'sell')):
    ix=s==side;rob[ix]=z[ix]@self.R[mode,m][k]
   rs=np.column_stack((.55*rob[:,0]+.45*rob[:,1]+.10*rob[:,2],.45*rob[:,0]+.35*rob[:,1]+.15*rob[:,2]+.20*rob[:,3]));scores=[];sides=[]
   for variant in (0,1):
    if m==1:sc,sd=b[:,1],b[:,0]
    else:sc,sd=self.opp['calc'](a,s,z,self.O[mode,m],variant)
    scores.append(sc);sides.append(sd)
   th=np.zeros(2) if m==1 else self.th[mode,m];out.append(np.column_stack((x,pred,rob,rs,*scores,*sides,np.broadcast_to(th,(n,2)))))
  result=np.column_stack((*out,np.full(n,m),np.full(n,m>1)));assert result.shape==(n,424) and np.isfinite(result).all();return np.ascontiguousarray(result,dtype='f8')
