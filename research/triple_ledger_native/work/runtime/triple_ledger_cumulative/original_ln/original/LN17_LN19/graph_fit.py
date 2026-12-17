import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import numpy as np, torch as T, torch.nn as nn, itertools,json,sys,pathlib
T.set_num_threads(1);T.manual_seed(70619)
P=pathlib.Path(__file__).parent;D=np.dtype([('y','<i4'),('w','<i4'),('on','<i4'),('bar','<i4'),('x','<f4',(754,))]);a=np.concatenate([np.fromfile(P/f'ktrain{m:02}.bin',D) for m in range(1,5)])
ix=np.array([np.r_[8*i:8*i+8,64+14*i:64+14*i+14,416+10*i:416+10*i+10,552+4*i:552+4*i+4,616+12*i:616+12*i+12] for i in range(8)])
pairs=np.array(list(itertools.combinations(range(8),2)));l,r=pairs.T
x=a['x'];raw=x[:,ix].astype('f4');mu=raw.mean(0,dtype='f8').astype('f4');sd=np.maximum(raw.std(0,dtype='f8'),1e-5).astype('f4');X=np.clip((raw-mu)/sd,-8,8);G=np.stack([raw[:,l,22]*raw[:,r,22],raw[:,l,28]*raw[:,r,28],1/(1+abs(raw[:,l,27]-raw[:,r,27])),1/(1+abs(raw[:,l,32]-raw[:,r,32])),raw[:,l,30]*raw[:,r,30]],axis=2);assert np.isfinite(X).all() and np.isfinite(G).all();X=T.from_numpy(X);G=T.from_numpy(G);Y=T.from_numpy(a['y'].copy());W=T.from_numpy(a['w'].astype('f4'));del a,raw,x
class Model(nn.Module):
 def __init__(self,coupled):
  super().__init__();self.coupled=coupled;self.w=nn.Parameter(T.randn(8,6,48)*.05);self.b=nn.Parameter(T.zeros(8,6));self.n=nn.Parameter(T.randn(8,6,2)*.03);self.c=nn.Parameter(T.tensor([-3.,0.]));self.e=nn.Parameter(T.randn(28,6,2)*.025);self.g=nn.Parameter(T.zeros(28,6))
 def forward(self,x,g):
  z=T.einsum('bik,ihk->bih',x,self.w)+self.b;z=z/(1+z.abs());out=T.einsum('bih,iho->bo',z,self.n)+self.c
  if self.coupled:
   gate=T.einsum('bej,ej->be',g,self.g[:,1:])+self.g[:,0];gate=.5+.5*gate/(1+gate.abs());out=out+T.einsum('beh,eho->bo',z[:,l]*z[:,r]*gate[:,:,None],self.e)
  return out
name=sys.argv[1];coupled=name=='graph';model=Model(coupled);opt=T.optim.AdamW(model.parameters(),lr=.008,weight_decay=.002);rng=T.Generator().manual_seed(331)
for ep in range(20):
 total=0
 for k in T.randperm(len(X),generator=rng).split(2048):
  z=model(X[k],G[k]);y=Y[k];w=W[k];pos=(y>0);a_loss=nn.functional.binary_cross_entropy_with_logits(z[:,0],pos.float(),reduction='none');d_loss=nn.functional.binary_cross_entropy_with_logits(z[:,1],(y==1).float(),reduction='none');loss=(w*a_loss).sum()/w.sum()+.35*(w*pos*d_loss).sum()/(w*pos).sum().clamp_min(1);opt.zero_grad();loss.backward();opt.step();total+=loss.item()*len(k)
 if ep%5==4:print(name,ep+1,total/len(X),flush=True)
state={k:v.detach().numpy() for k,v in model.state_dict().items()};np.savez_compressed(P/f'{name}.npz',**state,mu=mu,sd=sd,ix=ix,pairs=pairs,coupled=np.int32(coupled));arrs=[np.array([int(coupled)],'f4'),mu,sd,state['w'],state['b'],state['n'],state['c'],state['e'],state['g']];(P/f'{name}.txt').write_text('\n'.join(' '.join(f'{float(v):.9g}' for v in ar.ravel()) for ar in arrs)+'\n');sample=np.arange(0,len(X),31)[:2048];p=model(X[sample],G[sample]).detach().sigmoid().numpy();out=np.stack([p[:,0]*p[:,1],p[:,0]*(1-p[:,1])],1);a=np.concatenate([np.fromfile(P/f'ktrain{m:02}.bin',D) for m in range(1,5)]);np.savez_compressed(P/f'{name}_fixture.npz',x=a['x'][sample],p=out)
