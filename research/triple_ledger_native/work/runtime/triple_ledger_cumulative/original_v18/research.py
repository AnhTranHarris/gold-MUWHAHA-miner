import os
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='2'
import numpy as np,pandas as pd,torch,sys,time,ctypes as C
from torch import nn
from pathlib import Path
P=Path('/tmp/aovl17');T=Path('/tmp/aovl18');O=Path(__file__).resolve().parent;V=Path('/tmp/aovl16')
D=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('mask','<i4'),('pop','<i4'),('idx','<i4'),('y','<i4',(2,)),('pad','<i4')]);torch.set_num_threads(2);torch.manual_seed(1800)
SEA=T/'sealed/AOVL30_v17'
def load(m):
 r=np.fromfile(P/f'm{m}.rows',D);n=len(r);p=np.full((n,2),-1,'i1');a=np.load(V/f'input{m}.npz');i=np.searchsorted(r['f'],a['f']);assert np.array_equal(r['f'][i],a['f']);p[i]=a['p'];return r,p

def features(r,m,ix):
 n=len(r);a=np.column_stack([np.memmap(T/f'm{m}.x','f4','r').reshape(n,96)[ix],np.arcsinh(np.memmap(P/f'm{m}.feat','f4','r').reshape(n,72)[ix]),np.arcsinh(np.memmap(P/f'm{m}.top','f4','r').reshape(n,84)[ix]),np.arcsinh(np.memmap(P/f'm{m}.reg','f4','r').reshape(n,84)[ix]),(r['pop'][ix,None]==np.arange(4)),np.sin(r['dt'][ix]/86400000*2*np.pi),np.cos(r['dt'][ix]/86400000*2*np.pi)]).astype('f4');return np.nan_to_num(a,copy=False,posinf=0,neginf=0).clip(-12,12)
def sample(m):
 r,p=load(m);n=len(r);rng=np.random.default_rng(180000+m);elig=(r['valid']>0)&(r['t']-r['dt']<=2000)&(r['dt']<r['dt'][-1]-35000);idx=np.flatnonzero(elig);a=rng.choice(idx,min(70000,len(idx)),replace=False);b=np.flatnonzero(elig&(p>=0).any(1));b=rng.choice(b,min(50000,len(b)),replace=False);i=np.unique(np.r_[a,b]);X=features(r,m,i);Y=np.memmap(T/f'm{m}.y','f4','r').reshape(n,24)[i].copy();np.savez(T/f'train{m}.npz',x=X,y=Y,p=p[i],g=r['y'][i]);return len(i)
class Model(nn.Module):
 def __init__(self,d):
  super().__init__();self.core=nn.Sequential(nn.Linear(d,80),nn.LayerNorm(80),nn.SiLU(),nn.Linear(80,48),nn.SiLU(),nn.Linear(48,24))
 def forward(self,x):return self.core(x)
def targets(Y,g,p,s):
 own=Y[:,12*s:12*s+12];opp=Y[:,12*(1-s):12*(1-s)+12];w=g>0;act=(p==s).any(1);virt=(p>=0).any(1)&(g.max(1)>0);best=(g[:,s]>g[:,1-s])|((g[:,s]==g[:,1-s])&(s==0));paired=(p==1-s).any(1)
 binary=np.column_stack([own[:,:6]>0,w[:,s]&~w[:,1-s],best,w[:,s],best]).astype('f4');reg=np.column_stack([np.arcsinh(own[:,:6]/100),own[:,6:9],np.arcsinh(own[:,9]/100),own[:,10],w[:,s].astype('f4')-w[:,1-s],np.clip((g[:,s]-g[:,1-s])/100,-15,15),np.arcsinh(g[:,s]/100)]).astype('f4');mask=np.ones((len(Y),24),'f4');mask[:,8]=act;mask[:,9]=virt;mask[:,21:23]=paired[:,None];mask[:,23]=act;return np.column_stack([binary,reg]),mask

def train(m):
 ds=[np.load(T/f'train{k}.npz') for k in range(max(1,m-3),m)];X=np.concatenate([d['x'] for d in ds]);Y=np.concatenate([d['y'] for d in ds]);p=np.concatenate([d['p'] for d in ds]);g=np.concatenate([d['g'] for d in ds]);mu=X.mean(0);sd=np.maximum(X.std(0),.05);X=torch.from_numpy(np.clip((X-mu)/sd,-8,8));out=[];torch.manual_seed(18000+m)
 for s in (0,1):
  y,w=targets(Y,g,p,s);y=torch.from_numpy(y);w=torch.from_numpy(w);net=Model(X.shape[1]);opt=torch.optim.AdamW(net.parameters(),lr=.002,weight_decay=.015);net.train()
  for ep in range(5):
   for i in torch.randperm(len(X)).split(2048):
    z=net(X[i]);v=y[i];a=w[i];l1=nn.functional.binary_cross_entropy_with_logits(z[:,:10],v[:,:10],reduction='none');l2=nn.functional.smooth_l1_loss(z[:,10:],v[:,10:],reduction='none');l=torch.cat([l1,l2],1);loss=(l*a).sum()/a.sum();opt.zero_grad();loss.backward();opt.step()
  net.eval();out.append(net);torch.save({'state':net.state_dict(),'mu':mu,'sd':sd},O/f'net_{m}_{s}.pt')
 return out,mu,sd,len(X)

def predict(m,r,models,mu,sd):
 n=len(r);z=np.empty((n,2,24),'f4')
 with torch.inference_mode():
  for lo in range(0,n,32768):
   ix=slice(lo,min(n,lo+32768));x=torch.from_numpy(np.clip((features(r,m,ix)-mu)/sd,-8,8));
   for s,net in enumerate(models):
    a=net(x);a[:,:10]=a[:,:10].sigmoid();z[ix,s]=a.numpy()
 return z

def score(z):
 # paired probabilities and ordered horizon morphology; separate actual and virtual authority
 d=z[:,0]-z[:,1];a=d[:,5];path=(d[:,:6]@np.array([.025,.035,.04,.05,.1,.75],'f4'))+.08*d[:,15];ex=d[:,6];dom=d[:,7]+.12*d[:,15];paired=(z[:,0,21]-z[:,1,21])/2+.12*(z[:,0,22]-z[:,1,22])/2;coop=.35*path+.25*ex+.18*dom+.22*paired+.10*d[:,9]+.03*d[:,8];return np.column_stack([path,ex,dom,paired,coop]).astype('f4')

def grade(r,o,p,model,m,mode):
 i=np.flatnonzero(o>=0);s=o[i];v=r['valid'][i]>0;g=r['y'][i,s];u=r['y'][i,1-s];w=v&(g>0);ex=v&((g>0)!=(u>0));b=s==0;chg=(o!=p)&(o>=0)&(p>=0);ci=np.flatnonzero(chg&(r['valid']>0));cy=r['y'][ci,o[ci]];py=r['y'][ci,p[ci]];rec=dict(month=m,schedule=mode,model=model,trades=len(i),strict=int(v.sum()),wins=int(w.sum()),net_cents=int(g[v].sum(dtype='i8')),unknown=int((~v).sum()),zero=int((v&(g==0)).sum()),losses=int((v&(g<0)).sum()),gross_profit=int(g[w].sum(dtype='i8')),gross_loss=int(g[v&(g<0)].sum(dtype='i8')),exclusive=int(ex.sum()),exclusive_correct=int((ex&w).sum()),regret=int(np.maximum(u[v]-g[v],0).sum(dtype='i8')),buy_trades=int(b.sum()),buy_wins=int((b&w).sum()),buy_net=int(g[b&v].sum(dtype='i8')),sell_trades=int((~b).sum()),sell_wins=int((~b&w).sum()),sell_net=int(g[(~b)&v].sum(dtype='i8')),changed=int(chg.sum()),rescued=int(((cy>0)&(py<=0)).sum()),damaged=int(((cy<=0)&(py>0)).sum()),direction_delta=int((cy-py).sum(dtype='i8')));return rec

def cal(r,p,scores,cols,allow):
 # choose independent BUY/SELL thresholds on prior month's originally generated predictions.
 # exact fixed-entry win/net constraints (including all known outcomes); no future month tuning.
 result=[]
 for s in (0,1):
  if s not in allow:result.append(np.inf);continue
  j=np.flatnonzero((p==1-s)&(r['valid']>0));z=scores[j,cols]*(1 if s==0 else -1);y=r['y'][j];dv=(y[:,s]>0).astype('i4')-(y[:,1-s]>0).astype('i4');dc=y[:,s].astype('i8')-y[:,1-s];best=(0,0);th=np.inf
  for q in [.0,.2,.4,.6,.75,.85,.92,.96,.98,.99,.995,.999]:
   t=max(0.,float(np.quantile(z,q)));k=z>t;w=int(dv[k].sum());c=int(dc[k].sum());
   if w>=0 and c>=0 and (w,c)>best:best=(w,c);th=t
  result.append(th)
 return result

def apply(p,z,th):
 o=p.copy();o[(p==1)&(z>th[0])]=0;o[(p==0)&(-z>th[1])]=1;return o
CFG=[('R110_buy_path',0,[0]),('R111_sell_path',0,[1]),('R112_exclusive',1,[0,1]),('R113_dominance',2,[0,1]),('R114_paired',3,[0,1]),('R115_coop',4,[0,1])]

def main(m):
 r,p=load(m);n=len(r);start=time.time();rows=[];cr=[];sc=None
 if m>=2:
  nets,mu,sd,nt=train(m);z=predict(m,r,nets,mu,sd);sc=score(z);np.save(T/f'score{m}.npy',sc);# additional predictions for full-population admission (R115)
  # side value based on independent probabilities & expected path utility; no labels in scores
  qual=2.0*z[:,:,5]+np.clip(z[:,:,15],-2,3)+.3*z[:,:,6]+.1*z[:,:,9];np.save(T/f'quality{m}.npy',qual.astype('f4'));np.savez_compressed(O/f'prediction_receipt_{m}.npz',mean=z.mean(0),std=z.std(0),train_rows=nt);del z
 if m>=3:pr,pp=load(m-1);ps=np.load(T/f'score{m-1}.npy',mmap_mode='r')
 for mode in (0,1):
  parent=p[:,mode];save={'f':r['f']};rows.append(grade(r,parent,parent,'parent',m,mode))
  for name,k,allow in CFG:
   th=cal(pr,pp[:,mode],ps,k,allow) if m>=3 else [np.inf,np.inf];o=apply(parent,sc[:,k],th) if sc is not None else parent.copy();rows.append(grade(r,o,parent,name,m,mode));cr.append(dict(month=m,schedule=mode,model=name,buy=th[0],sell=th[1]));assert np.array_equal(o>=0,parent>=0);save[name+'_sell']=np.packbits(o==1)
  # unrestricted standalone selector diagnostic at fixed entries
  o=parent.copy();i=o>=0
  if sc is not None:o[i]=(sc[i,4]<0).astype('i1')
  rows.append(grade(r,o,parent,'R115_unrestricted',m,mode));save['R115_unrestricted_sell']=np.packbits(o==1);save['parent_chosen']=np.packbits(parent>=0);save['parent_sell']=np.packbits(parent==1);np.savez_compressed(O/f'decisions_{mode}_{m}.npz',**save)
 pd.DataFrame(rows).to_csv(O/f'monthly_{m}.csv',index=False);pd.DataFrame(cr).to_csv(O/f'calibration_{m}.csv',index=False);nt=sample(m);print('MONTH',m,'sample',nt,'seconds',round(time.time()-start,1),flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
