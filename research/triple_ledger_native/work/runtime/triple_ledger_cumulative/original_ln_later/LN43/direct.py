import os
os.environ['OMP_NUM_THREADS']='3';os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['MKL_NUM_THREADS']='3'
import numpy as np,pandas as pd,torch,json,pathlib
from common import *
from torch import nn
P=pathlib.Path(__file__).parent;W=P.parent/'raw';M=P/'models';torch.set_num_threads(3);torch.manual_seed(4303);rng=np.random.default_rng(4303)
# Direct stopping objective: probability-weighted reward over feasible causal stopping times.
# No oracle target or best exit is used in the feature vector. Training utility is actual quote payoff.
p=np.load(W/'predictions.npz')['prob'];X=[];V=[];O=[];WE=[];offset=0;N=[]
for m in range(1,10):
 q,k,y,mp=load(m);d=q['t'][k['ord']-1];f=q['t'][k['ord']];valid=(y['valid']==1)&(f-d<=2000)&(d%DAY>=120000)&(f%DAY<DAY-32000)&(d//DAY%5>=2);ii=np.flatnonzero(valid);n=min(15000,len(ii));ii=rng.choice(ii,n,replace=False);x=np.concatenate([y['s']['x'][ii,:-1],p[offset+ii,:,None]],axis=-1);X.append(x);V.append(y['s']['mark'][ii]/100.);O.append(y['best'][ii]/100.);WE.append(np.full(n,len(ii)/n if n else 0,np.float32));N.append(n);offset+=len(y)
X=torch.from_numpy(np.concatenate(X).astype('f4'));V=torch.from_numpy(np.concatenate(V).astype('f4'));oracle=torch.from_numpy(np.concatenate(O).astype('f4'));w=torch.from_numpy(np.concatenate(WE));w=w/w.mean();del O,WE
# 2 architectures: reward-maximizing direct policy; opportunity preservation with separate
# profitable-path and nonpositive-path utility. The cohort weight is an offline label only.
class Net(nn.Module):
 def __init__(self):
  super().__init__();self.net=nn.Sequential(nn.Linear(34,48),nn.SiLU(),nn.Linear(48,24),nn.SiLU(),nn.Linear(24,1));nn.init.constant_(self.net[-1].bias,-2.2)
 def forward(self,x):return self.net(x).squeeze(-1)
models={};train=[]
for name in ['direct_economic','direct_preservation']:
 net=Net();opt=torch.optim.AdamW(net.parameters(),lr=.0015,weight_decay=.005)
 reward=V-.02
 # tail containment and selective retention of profitable opportunity, not a blanket immediate-close penalty
 if name=='direct_preservation':reward=reward-.18*torch.relu(-reward-1.)+.18*torch.where(oracle[:,None]>0,torch.relu(reward),torch.zeros_like(reward))
 reward=reward.clamp(-10,10)
 for epoch in range(5):
  perm=torch.randperm(len(X));total=0.
  for i in perm.split(1024):
   z=net(X[i]);h=torch.sigmoid(z);survival=torch.cumprod(1-h,dim=1);pm=torch.cat([h*torch.cat([torch.ones_like(h[:,:1]),survival[:,:-1]],1),survival[:,-1:]],1);u=(pm*reward[i]).sum(1);# annealed exploration, avoids hard boundary from initialization
   entropy=-(pm*torch.log(pm+1e-8)).sum(1);loss=-(w[i]*(u+.005*(1-epoch/5)*entropy)).mean();opt.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),2.);opt.step();total+=float(loss.detach())*len(i)
  train.append(dict(model=name,epoch=epoch,loss=total/len(X)));print(name,epoch,total/len(X),flush=True)
 net.eval();models[name]=net;layers=[]
 for l in net.net:
  if isinstance(l,nn.Linear):layers.append(dict(w=l.weight.detach().numpy().tolist(),b=l.bias.detach().numpy().tolist()))
 (M/f'{name}.json').write_text(json.dumps(layers,separators=(',',':')))
 # portable text weights for C++
 with open(M/f'{name}.nn','w') as f:
  f.write(str(len(layers))+'\n');
  for l in layers:
   a=np.asarray(l['w']);b=np.asarray(l['b']);f.write(f'{a.shape[0]} {a.shape[1]}\n');np.savetxt(f,a,fmt='%.10g');np.savetxt(f,b[None,:],fmt='%.10g')
 del reward
pd.DataFrame(train).to_csv(P/'direct_train.csv',index=False);(P/'direct_fit_receipt.json').write_text(json.dumps({'training_paths':len(X),'month_samples':N,'epochs':5,'widths':[34,48,24,1]},indent=2));del X,V,oracle,w
# Export compact predictions for actual C++ parity later; grade all paths and policy alternatives.
offset=0;preds={n:[] for n in models}
for m in range(1,10):
 q,k,y,mp=load(m)
 for name,net in models.items():
  out=np.empty((len(y),S-1),np.float32)
  with torch.no_grad():
   for a in range(0,len(y),4096):
    b=min(a+4096,len(y));x=np.concatenate([y['s']['x'][a:b,:-1],p[offset+a:offset+b,:,None]],axis=-1);out[a:b]=torch.sigmoid(net(torch.from_numpy(x))).numpy()
  preds[name].append(out)
 offset+=len(y)
np.savez_compressed(W/'direct_predictions.npz',**{n:np.concatenate(x) for n,x in preds.items()});print('direct fit complete',flush=True)
