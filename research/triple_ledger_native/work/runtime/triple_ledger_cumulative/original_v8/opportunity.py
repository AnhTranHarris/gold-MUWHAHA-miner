"""R31: prior-month robust opportunity ranking; candidate labels are offline probes.
Two separate direction/selection designs. January inherits parent. Never use future labels to decide.
"""
from robust import phi,solve
from fit import *
from numba import njit
@njit(cache=True)
def schedule(dt,t,score,side,th):
 out=np.full(len(dt),-1,np.int32);slots=np.full(3,-1,np.int64)
 for i in range(len(dt)):
  if score[i]<th:continue
  k=-1
  for j in range(3):
   if slots[j]<dt[i]:k=j;break
  if k<0:continue
  if t[i]-dt[i]>2000:slots[k]=dt[i]+2000
  else:out[i]=side[i];slots[k]=t[i]+30000
 return out

def calc(a,s,z,w,variant):
 p=(z@w).reshape(-1,2,4);win=np.clip(p[:,:,0],0,1);u=p[:,:,1];r=np.clip(p[:,:,2],0,1);worst=p[:,:,3];q=.50*win+.30*r+.10*np.tanh(u)+.10*np.tanh(worst)
 # Preserve inherited side in one experiment; second permits independent economically stronger side.
 side=s.copy()
 if variant==1:
  diff=q[:,1]-q[:,0];mask=np.abs(diff)>.045;side[mask]=(diff[mask]>0).astype('i4')
 op=a['p'][np.arange(len(a)),1+side];new=q[np.arange(len(a)),side]
 score=.60*op+.40*new if variant==0 else .35*op+.65*new
 return score,side

def calibrate(a,score,side,n):
 lo=float(score.min())-1;hi=float(score.max())+1
 for k in range(22):
  mid=(lo+hi)/2;c=int((schedule(a['dt'].copy(),a['t'].copy(),score,side,mid)>=0).sum())
  if c>n:lo=mid
  else:hi=mid
 return hi

def run(mode):
 rng=np.random.default_rng(3100+mode);G=H=None;prev=None;receipts=[];n=0
 for m in range(1,10):
  a,b,s,x=data(m,mode);z=phi(x);d=np.fromfile(T/f'm{m}.stress','i4').reshape(-1,3,3);D=z.shape[1]
  if G is None:G=np.zeros((D,D),'f8');H=np.zeros((D,8),'f8')
  w=solve(G+np.eye(D)*900.,H,assume_a='pos');np.savez_compressed(O/f'opportunity_{mode}_{m}.npz',coef=w)
  for variant,name in [(0,'R31_rank_parent'),(1,'R31_rank_joint')]:
   if prev is None:o=b.copy();threshold=np.nan
   else:
    pa,ps,pz,pn=prev;sc,sd=calc(pa,ps,pz,w,variant);threshold=calibrate(pa,sc,sd,pn);sc,sd=calc(a,s,z,w,variant);o=np.zeros(len(a),U);o['side']=schedule(a['dt'].copy(),a['t'].copy(),sc,sd,threshold);o['score']=sc
   o.tofile(T/f'r{mode}/m{m}_{name}.bin');receipts.append(dict(schedule=mode,month=m,model=name,prior_rows=n,threshold=threshold,trades=int((o['side']>=0).sum())))
  mask=(a['valid']>0)&np.all(d[:,:,0]>0,axis=1)&(a['t']+32500<a['dt'][-1]);i=np.flatnonzero(mask);i=np.sort(rng.choice(i,min(len(i),12000),replace=False));Y=np.concatenate([a['y'][i,None,:],d[i,:,1:]],axis=1);target=np.stack([(Y[:,0,:]>0).astype('f4'),np.arcsinh(Y[:,0,:]/100.),(Y>0).mean(1),np.arcsinh(Y.min(1)/100.)],axis=2).reshape(-1,8);A=z[i].astype('f8');G+=A.T@A;H+=A.T@target;n+=len(i);prev=(a,s,z,int((b['side']>=0).sum()));print('opportunity',mode,m,flush=True)
 pd.DataFrame(receipts).to_csv(O/f'opportunity_training_{mode}.csv',index=False)
if __name__=='__main__':
 import sys
 run(int(sys.argv[1]))
