import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import numpy as np,torch as T,torch.nn as nn,torch.nn.functional as F,pathlib,sys
T.set_num_threads(1);T.manual_seed(90441);P=pathlib.Path(__file__).parent;D=np.dtype([('decision','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('x','<f4',(58,)),('base','<f4',(2,))]);a=np.concatenate([np.fromfile(P/f'innov{m:02}.bin',D) for m in [3,4]]);name=sys.argv[1];use=name=='innovation';p=a['base'];any0=np.clip(p.sum(1),1e-6,1-1e-6);side=np.clip(p[:,0]/any0,1e-6,1-1e-6);g=np.stack([np.log(any0/(1-any0)),np.log(side/(1-side))],1);raw=np.c_[a['x'],g];raw[:,4:58]=raw[:,4:58] if use else 0;mu=raw.mean(0,dtype='f8').astype('f4');sd=np.maximum(raw.std(0,dtype='f8'),1e-5).astype('f4');X=T.from_numpy(np.clip((raw-mu)/sd,-8,8));G=T.from_numpy(g);Y=T.from_numpy(a['y'].copy());W=T.from_numpy(a['w'].astype('f4'));del raw
class Model(nn.Module):
 def __init__(self):super().__init__();self.w=nn.Parameter(T.randn(16,60)*.04);self.b=nn.Parameter(T.zeros(16));self.n=nn.Parameter(T.randn(2,16)*.02);self.c=nn.Parameter(T.zeros(2))
 def forward(self,x,g):z=x@self.w.T+self.b;z=z/(1+z.abs());return g+self.c+z@self.n.T
m=Model();opt=T.optim.AdamW(m.parameters(),lr=.006,weight_decay=.002);rng=T.Generator().manual_seed(724)
for ep in range(16):
 for k in T.randperm(len(X),generator=rng).split(2048):
  z=m(X[k],G[k]);y=Y[k];w=W[k];pos=y>0;loss=(w*F.binary_cross_entropy_with_logits(z[:,0],pos.float(),reduction='none')).sum()/w.sum()+.35*(w*pos*F.binary_cross_entropy_with_logits(z[:,1],(y==1).float(),reduction='none')).sum()/(w*pos).sum().clamp_min(1);opt.zero_grad();loss.backward();opt.step()
 if ep%4==3:print(name,ep+1,loss.item(),flush=True)
s={k:v.detach().numpy() for k,v in m.state_dict().items()};np.savez_compressed(P/f'{name}.npz',**s,mu=mu,sd=sd,use=np.int32(use));(P/f'{name}.txt').write_text('\n'.join(' '.join(f'{float(v):.9g}' for v in ar.ravel()) for ar in [np.array([int(use)]),mu,sd,s['w'],s['b'],s['n'],s['c']])+'\n');sample=np.arange(0,len(X),31)[:2048];p=m(X[sample],G[sample]).detach().sigmoid().numpy();np.savez_compressed(P/f'{name}_fixture.npz',x=a['x'][sample],base=a['base'][sample],p=np.stack([p[:,0]*p[:,1],p[:,0]*(1-p[:,1])],1));print('completed',name,len(X))
