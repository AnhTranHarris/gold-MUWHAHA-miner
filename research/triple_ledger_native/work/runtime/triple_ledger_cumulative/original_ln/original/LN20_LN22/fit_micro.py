import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import numpy as np,torch as T,torch.nn as nn,torch.nn.functional as F,pathlib,sys
T.set_num_threads(1);T.manual_seed(71121);P=pathlib.Path(__file__).parent
D=np.dtype([('decision','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('x','<f4',(754,)),('micro','<f4',(72,)),('target','<f4',(5,)),('pad','V4')]);AD=np.dtype([('decision','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('x','<f4',(754,)),('aux','<f4',(8,5))]);
def graph_logits(x):
 m=np.load(P/'control_aux.npz');ix=m['ix'];l,r=m['pairs'].T;out=np.empty((len(x),2),'f4')
 for start in range(0,len(x),8192):
  raw=x[start:start+8192,ix];v=np.clip((raw-m['mu'])/m['sd'],-8,8);z=np.einsum('bik,ihk->bih',v,m['w'])+m['b'];z=z/(1+abs(z));o=np.einsum('bih,iho->bo',z,m['n'])+m['c'];G=np.stack([raw[:,l,22]*raw[:,r,22],raw[:,l,28]*raw[:,r,28],1/(1+abs(raw[:,l,27]-raw[:,r,27])),1/(1+abs(raw[:,l,32]-raw[:,r,32])),raw[:,l,30]*raw[:,r,30]],2);g=np.einsum('bej,ej->be',G,m['g'][:,1:])+m['g'][:,0];g=.5+.5*g/(1+abs(g));o+=np.einsum('beh,eho->bo',z[:,l]*z[:,r]*g[:,:,None],m['e']);out[start:start+len(o)]=o
 return out
class Model(nn.Module):
 def __init__(self):
  super().__init__();self.w=nn.Parameter(T.randn(16,74)*.05);self.b=nn.Parameter(T.zeros(16));self.n=nn.Parameter(T.randn(2,16)*.02);self.c=nn.Parameter(T.zeros(2));self.couple=nn.Parameter(T.randn(2,16)*.02)
 def latent(self,x):
  z=x@self.w.T+self.b;return z/(1+z.abs())
 def forward(self,x,g):
  z=self.latent(x);return g+self.c+z@self.n.T+(z@self.couple.T)*T.tanh(g),z

def auxloss(z,a,w):
 valid=a[:,0]>0;w=w*valid;loss=F.smooth_l1_loss(z[:,:4],a[:,1:],reduction='none').mean(1);return (w*loss).sum()/w.sum().clamp_min(1)
def entryloss(o,y,w):
 pos=y>0;return (w*F.binary_cross_entropy_with_logits(o[:,0],pos.float(),reduction='none')).sum()/w.sum()+.35*(w*pos*F.binary_cross_entropy_with_logits(o[:,1],(y==1).float(),reduction='none')).sum()/(w*pos).sum().clamp_min(1)
if __name__=='__main__':
 a=np.concatenate([np.fromfile(P/f'micro{m:02}.bin',D) for m in range(1,5)]);b=np.concatenate([np.fromfile(P/f'train{m:02}.bin',AD) for m in range(1,5)]);
 for k in ['decision','fill','y','w','x']:assert np.array_equal(a[k],b[k]),k
 del b;g=graph_logits(a['x']);raw=np.c_[a['micro'],g].astype('f4');mu=raw.mean(0,dtype='f8').astype('f4');sd=np.maximum(raw.std(0,dtype='f8'),1e-5).astype('f4');X=T.from_numpy(np.clip((raw-mu)/sd,-8,8));G=T.from_numpy(g);Y=T.from_numpy(a['y'].copy());W=T.from_numpy(a['w'].astype('f4'));A=T.from_numpy(a['target'].copy());del a,raw
 name=sys.argv[1];supervised=name=='micro_supervised';model=Model();rng=T.Generator().manual_seed(420)
 if supervised:
  opt=T.optim.AdamW([model.w,model.b],lr=.008,weight_decay=.001)
  for ep in range(8):
   for k in T.randperm(len(X),generator=rng).split(2048):
    loss=auxloss(model.latent(X[k]),A[k],W[k]);opt.zero_grad();loss.backward();opt.step()
   if ep%4==3:print(name,'pre',ep+1,loss.item(),flush=True)
 opt=T.optim.AdamW(model.parameters(),lr=.006,weight_decay=.002);rng=T.Generator().manual_seed(535)
 for ep in range(14):
  for k in T.randperm(len(X),generator=rng).split(2048):
   o,z=model(X[k],G[k]);loss=entryloss(o,Y[k],W[k]);
   if supervised:loss=loss+.5*auxloss(z,A[k],W[k])
   opt.zero_grad();loss.backward();opt.step()
  if ep%4==3:print(name,'entry',ep+1,loss.item(),flush=True)
 state={k:v.detach().numpy() for k,v in model.state_dict().items()};np.savez_compressed(P/f'{name}.npz',**state,mu=mu,sd=sd);arrs=[mu,sd,state['w'],state['b'],state['n'],state['c'],state['couple']];(P/f'{name}.txt').write_text('\n'.join(' '.join(f'{float(v):.9g}' for v in ar.ravel()) for ar in arrs)+'\n');print('completed',name,len(X),flush=True)
