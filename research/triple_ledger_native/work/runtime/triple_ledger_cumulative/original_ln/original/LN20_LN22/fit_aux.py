import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import numpy as np,torch as T,torch.nn as nn,torch.nn.functional as F,itertools,json,sys,pathlib
T.set_num_threads(1);T.manual_seed(70619);P=pathlib.Path(__file__).parent
D=np.dtype([('decision','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('x','<f4',(754,)),('aux','<f4',(8,5))]);a=np.concatenate([np.fromfile(P/f'train{m:02}.bin',D) for m in range(1,5)])
ix=np.array([np.r_[8*i:8*i+8,64+14*i:64+14*i+14,416+10*i:416+10*i+10,552+4*i:552+4*i+4,616+12*i:616+12*i+12] for i in range(8)]);pairs=np.array(list(itertools.combinations(range(8),2)));l,r=pairs.T
raw=a['x'][:,ix];mu=raw.mean(0,dtype='f8').astype('f4');sd=np.maximum(raw.std(0,dtype='f8'),1e-5).astype('f4');X=T.from_numpy(np.clip((raw-mu)/sd,-8,8));G=T.from_numpy(np.stack([raw[:,l,22]*raw[:,r,22],raw[:,l,28]*raw[:,r,28],1/(1+abs(raw[:,l,27]-raw[:,r,27])),1/(1+abs(raw[:,l,32]-raw[:,r,32])),raw[:,l,30]*raw[:,r,30]],2));Y=T.from_numpy(a['y'].copy());W=T.from_numpy(a['w'].astype('f4'));A=T.from_numpy(a['aux'].copy());del a,raw
class Model(nn.Module):
 def __init__(self):
  super().__init__();self.w=nn.Parameter(T.randn(8,6,48)*.05);self.b=nn.Parameter(T.zeros(8,6));self.n=nn.Parameter(T.randn(8,6,2)*.03);self.c=nn.Parameter(T.tensor([-3.,0.]));self.e=nn.Parameter(T.randn(28,6,2)*.025);self.g=nn.Parameter(T.zeros(28,6))
 def latent(self,x):
  z=T.einsum('bik,ihk->bih',x,self.w)+self.b;return z/(1+z.abs())
 def forward(self,x,g):
  z=self.latent(x);out=T.einsum('bih,iho->bo',z,self.n)+self.c;gate=T.einsum('bej,ej->be',g,self.g[:,1:])+self.g[:,0];gate=.5+.5*gate/(1+gate.abs());out=out+T.einsum('beh,eho->bo',z[:,l]*z[:,r]*gate[:,:,None],self.e);return out,z

def auxloss(z,a,w):
 valid=a[:,:,0]>0;hit=a[:,:,1];target=T.where(hit==1,1,T.where(hit==-1,2,0)).long();lg=T.cat([T.zeros_like(z[:,:,:1]),4*z[:,:,:2]],2);ce=F.cross_entropy(lg.flatten(0,1),target.flatten(),reduction='none').reshape_as(hit);mask=valid&(hit!=2);wt=w[:,None]*mask;loss=(ce*wt).sum()/wt.sum().clamp_min(1);actual=T.stack([a[:,:,2],a[:,:,3],T.tanh(a[:,:,4]/2)],2);reg=F.smooth_l1_loss(z[:,:,2:5],actual,reduction='none').mean(2);wt=w[:,None]*valid;return loss+.8*(reg*wt).sum()/wt.sum().clamp_min(1)
def entryloss(o,y,w):
 pos=y>0;return (w*F.binary_cross_entropy_with_logits(o[:,0],pos.float(),reduction='none')).sum()/w.sum()+.35*(w*pos*F.binary_cross_entropy_with_logits(o[:,1],(y==1).float(),reduction='none')).sum()/(w*pos).sum().clamp_min(1)
name=sys.argv[1];model=Model();pre=name in ('frozen_aux','joint_aux');rng=T.Generator().manual_seed(331)
if name=='joint_aux' and (P/'frozen_aux.npz').exists():
 a0=np.load(P/'frozen_aux.npz');model.w.data.copy_(T.from_numpy(a0['w']));model.b.data.copy_(T.from_numpy(a0['b']));print('reused identical pretrained encoder',flush=True)
elif pre:
 opt=T.optim.AdamW([model.w,model.b],lr=.008,weight_decay=.002)
 for ep in range(12):
  total=0
  for k in T.randperm(len(X),generator=rng).split(2048):
   loss=auxloss(model.latent(X[k]),A[k],W[k]);opt.zero_grad();loss.backward();opt.step();total+=loss.item()*len(k)
  if ep%4==3:print(name,'pre',ep+1,total/len(X),flush=True)
 if name=='frozen_aux':model.w.requires_grad_(False);model.b.requires_grad_(False)
opt=T.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=.006,weight_decay=.002);rng=T.Generator().manual_seed(992)
start=0
if name=='joint_aux' and (P/'joint_progress.pt').exists():
 ck=T.load(P/'joint_progress.pt',weights_only=True);model.load_state_dict(ck['model']);opt.load_state_dict(ck['opt']);rng.set_state(ck['rng']);start=ck['epoch'];print('resume',start,flush=True)
for ep in range(start,16):
 total=0
 for k in T.randperm(len(X),generator=rng).split(2048):
  o,z=model(X[k],G[k]);loss=entryloss(o,Y[k],W[k]);
  if name=='joint_aux':loss=loss+.35*auxloss(z,A[k],W[k])
  opt.zero_grad();loss.backward();opt.step();total+=loss.item()*len(k)
 if ep%4==3:
  print(name,'entry',ep+1,total/len(X),flush=True)
  if name=='joint_aux':T.save(dict(model=model.state_dict(),opt=opt.state_dict(),rng=rng.get_state(),epoch=ep+1),P/'joint_progress.pt')
state={k:v.detach().numpy() for k,v in model.state_dict().items()};np.savez_compressed(P/f'{name}.npz',**state,mu=mu,sd=sd,ix=ix,pairs=pairs,coupled=np.int32(1));arrs=[np.array([1],'f4'),mu,sd,state['w'],state['b'],state['n'],state['c'],state['e'],state['g']];(P/f'{name}.txt').write_text('\n'.join(' '.join(f'{float(v):.9g}' for v in ar.ravel()) for ar in arrs)+'\n');sample=np.arange(0,len(X),61)[:2048];p=model(X[sample],G[sample])[0].detach().sigmoid().numpy();out=np.stack([p[:,0]*p[:,1],p[:,0]*(1-p[:,1])],1);a=np.concatenate([np.fromfile(P/f'train{m:02}.bin',D) for m in range(1,5)]);np.savez_compressed(P/f'{name}_fixture.npz',x=a['x'][sample],p=out);print('completed',name,len(X),flush=True)
