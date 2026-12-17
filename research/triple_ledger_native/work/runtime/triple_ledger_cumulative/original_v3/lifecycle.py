# Continuous regime-conditioned economic path moments; independent per-side coefficients.
import sys,json
import numpy as np,pandas as pd
from formula import P,O,W,get,basis

def gates(r,s):
 x=r['x']; sign=1-2*s; vol=np.log1p(np.sqrt(np.expm1(np.minimum(x[:,34],25))+np.expm1(np.minimum(x[:,35],25))+np.expm1(np.minimum(x[:,36],25))+np.expm1(np.minimum(x[:,37],25)))/(x[:,225]+2));
 # Smooth, bounded context: predeclared activity pivot from training-only median; local trend agreement.
 h=1/(1+np.exp(-2*(vol-pivot))); u=1/(1+np.exp(-5*sign*(x[:,102]+x[:,103])));return np.column_stack([(1-h)*(1-u),(1-h)*u,h*(1-u),h*u]).astype('f')
vols=[]
for m in range(1,5):
 r,q=get(m);x=r['x'][::8];vols.append(np.log1p(np.sqrt(sum(np.expm1(np.minimum(x[:,j],25)) for j in [34,35,36,37]))/(x[:,225]+2)))
pivot=float(np.median(np.concatenate(vols)));stats={}
for m in range(1,5):
 r,q=get(m); valid=(r['complete']==1)&(r['gap']<=2000);ref=r['kind']==0;E=np.load(W/'work'/f'exec{m:02}.npz')['net'];
 for s in range(2):
  X,names=basis(r,q,s,True);G=gates(r,s);y=r['y'][:,s,:];first=np.where(y[:,5]>=0,np.exp(-np.maximum(y[:,5],0)/5000),0);Y=np.column_stack([np.tanh(y[:,0]/150),first,y[:,6]/30000,np.tanh(np.minimum(y[:,4],0)/100),np.tanh(E[:,s,1]/100)]).astype('f');
  for typ,mask in [('reference',valid&ref),('native',valid&~ref)]:
   mask=mask&np.isfinite(Y).all(1);XX=X[mask];YY=Y[mask]
   for k in range(4):
    w=G[mask,k];xx=XX*np.sqrt(w[:,None]);yy=YY*np.sqrt(w[:,None]);z=(typ,s,k);g=xx.T@xx;h=xx.T@yy;n=float(w.sum());p=stats.get(z);stats[z]=(g,h,n) if p is None else (p[0]+g,p[1]+h,p[2]+n)
 print('moment fit',m,flush=True)
co={}
for (typ,s,k),(g,h,n) in stats.items():
 reg=np.eye(len(h))*n*.003;reg[0,0]=0;co[f'{typ}_{s}_{k}']=np.linalg.solve(g.astype('d')+reg,h.astype('d')).astype('f')
np.savez(O/'lifecycle_coeff.npz',names=np.array(names),pivot=pivot,**co)
for m in range(1,10):
 r,q=get(m);out={}
 for s in range(2):
  X,names=basis(r,q,s,True);G=gates(r,s)
  for typ in ['reference','native']:
   out[f'{typ}_{s}']=sum(G[:,k,None]*(X@co[f'{typ}_{s}_{k}']) for k in range(4))
 np.savez(O/f'tmp_life{m:02}.npz',**out);print('moment score',m,flush=True)
