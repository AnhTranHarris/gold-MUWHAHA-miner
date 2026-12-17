import os
os.environ['OMP_NUM_THREADS']='1';os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,torch as T,torch.nn as nn,torch.nn.functional as F,pathlib
from fit_micro import D
T.set_num_threads(1);T.manual_seed(90421);P=pathlib.Path(__file__).parent;a=np.concatenate([np.fromfile(P/f'micro{m:02}.bin',D) for m in [1,2]]);x=a['micro'].copy();mu=x.mean(0,dtype='f8').astype('f4');sd=np.maximum(x.std(0,dtype='f8'),1e-5).astype('f4');X=T.from_numpy(np.clip((x-mu)/sd,-8,8));A=T.from_numpy(a['target'].copy());W=T.from_numpy(a['w'].astype('f4'));del a,x
class Model(nn.Module):
 def __init__(self):super().__init__();self.w=nn.Parameter(T.randn(12,72)*.04);self.b=nn.Parameter(T.zeros(12));self.o=nn.Parameter(T.randn(4,12)*.03);self.c=nn.Parameter(T.zeros(4))
 def forward(self,x):z=x@self.w.T+self.b;z=z/(1+z.abs());return T.tanh(z@self.o.T+self.c)
m=Model();opt=T.optim.AdamW(m.parameters(),lr=.01,weight_decay=.001);rng=T.Generator().manual_seed(87)
for ep in range(12):
 for k in T.randperm(len(X),generator=rng).split(2048):
  w=W[k]*(A[k,0]>0);loss=(F.smooth_l1_loss(m(X[k]),A[k,1:],reduction='none').mean(1)*w).sum()/w.sum().clamp_min(1);opt.zero_grad();loss.backward();opt.step()
 if ep%4==3:print(ep+1,loss.item(),flush=True)
s={k:v.detach().numpy() for k,v in m.state_dict().items()};np.savez_compressed(P/'forecast.npz',**s,mu=mu,sd=sd);(P/'forecast.txt').write_text('\n'.join(' '.join(f'{float(v):.9g}' for v in ar.ravel()) for ar in [mu,sd,s['w'],s['b'],s['o'],s['c']])+'\n');print('trained January-February',len(X))
