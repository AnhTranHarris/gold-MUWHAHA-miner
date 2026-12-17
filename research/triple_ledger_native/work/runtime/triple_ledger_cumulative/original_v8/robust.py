"""R30: expanding sufficient-statistics regression on joint normal/delayed execution grades.
Counterfactual targets are offline forensic labels, not second executed trades.
"""
from fit import *
from scipy.linalg import solve
# Bounded signed path geometry plus adviser agreement. Fixed transformation, no future fit.
def phi(x):
 z=np.tanh(x.astype('f4'));return np.column_stack([np.ones(len(z),'f4'),z,z*z,z[:,:72]*np.repeat(z[:,[170]],72,axis=1)]).astype('f4')
def run(mode):
 mats=None;recs=[];rng=np.random.default_rng(3030+mode)
 for m in range(1,10):
  a,b,s,x=data(m,mode);d=np.fromfile(T/f'm{m}.stress','i4').reshape(-1,3,3);v=a['y'];j=np.flatnonzero(b['side']>=0);ss=s[j];z=phi(x[j]);D=z.shape[1]
  if mats is None:mats=[(np.zeros((D,D),'f8'),np.zeros((D,4),'f8'),0) for _ in range(2)]
  pred=np.zeros((len(j),4),'f4');coef=[]
  for side in range(2):
   G,H,n=mats[side];w=solve(G+np.eye(D)*650.,H,assume_a='pos');coef.append(w);i=ss==side;pred[i]=z[i]@w
  np.savez_compressed(O/f'robust_{mode}_{m}.npz',buy=coef[0],sell=coef[1])
  # Two predeclared objectives: rescue/damage robustness and cost-aware cash robustness.
  for name,score in [('R30_robust',.55*pred[:,0]+.45*pred[:,1]+.10*pred[:,2]),('R30_robust_cash',.45*pred[:,0]+.35*pred[:,1]+.15*pred[:,2]+.20*pred[:,3])]:
   o=np.zeros(len(a),U);o['side']=-1;o['side'][j]=np.where(score>0,1-ss,ss);o['score'][j]=score;o.tofile(T/f'r{mode}/m{m}_{name}.bin')
  strict=(a['valid'][j]>0)&np.all(d[j,:,0]>0,axis=1)&(a['t'][j]+32500<a['dt'][-1]);i=np.flatnonzero(strict);i=np.sort(rng.choice(i,min(len(i),10000),replace=False));k=j[i];s0=ss[i];yy=np.concatenate([v[k,None,:],d[k,:,1:]],axis=1);vv=yy[np.arange(len(i))[:,None],np.arange(4)[None,:],s0[:,None]];alt=yy[np.arange(len(i))[:,None],np.arange(4)[None,:],1-s0[:,None]];h=(alt>0).astype('f4')-(vv>0).astype('f4');target=np.column_stack([h[:,0],h.mean(1),np.arcsinh((alt[:,0]-vv[:,0])/100.),np.arcsinh((alt.min(1)-vv.min(1))/100.)]);recs.append(dict(schedule=mode,month=m,training_rows_before=sum(q[2] for q in mats),new_strict_rows=len(i),scored=len(j)))
  for side in range(2):
   t=s0==side;A=z[i[t]].astype('f8');B=target[t];G,H,n=mats[side];mats[side]=(G+A.T@A,H+A.T@B,n+len(A))
  print('robust',mode,m,len(j),flush=True)
 pd.DataFrame(recs).to_csv(O/f'robust_training_{mode}.csv',index=False)
if __name__=='__main__':
 import sys
 run(int(sys.argv[1]))
