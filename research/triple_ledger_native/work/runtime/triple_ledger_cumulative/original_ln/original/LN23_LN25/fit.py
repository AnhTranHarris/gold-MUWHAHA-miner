import os,sys,json,pathlib,numpy as np,torch,torch.nn as nn,torch.nn.functional as fn
from sklearn.metrics import roc_auc_score
P=pathlib.Path(__file__).parent;torch.set_num_threads(3);torch.manual_seed(2301);rng=np.random.default_rng(2301)
H,K,L,N=8,24,8,198
D=np.dtype([('t','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('x','<f4',(N,))]);
def read(ms):return np.concatenate([np.fromfile(P/f'train{m:02}.bin',D) for m in ms])
class Model(nn.Module):
 def __init__(self,proto):
  super().__init__();self.proto=proto;self.w=nn.Parameter(torch.randn(H,L,K)*.10);self.b=nn.Parameter(torch.zeros(H,L));self.pr=nn.Parameter(torch.randn(H,6,L)*.20);self.local=nn.Parameter(torch.randn(H,3,L)*.15);self.lb=nn.Parameter(torch.zeros(H,3));self.gate=nn.Parameter(torch.randn(H,L)*.10);self.gb=nn.Parameter(torch.zeros(H));self.out=nn.Linear(51,3);self.shape=nn.Parameter(torch.zeros(H,6,K))
 def forward(self,x,aux=False):
  v=x[:,:192].reshape(-1,H,K);z=fn.softsign(torch.einsum('bhk,hlk->bhl',v,self.w)+self.b);a=torch.einsum('bhl,hdl->bhd',z,self.local)+self.lb
  if self.proto:
   dist=((z[:,:,None,:]-self.pr[None,:,:,:])**2).sum(-1).reshape(-1,H,3,2).amin(-1);a=a-dist
  if self.proto>=2:
   d0=((v[:,:,None,:]-self.shape[None,:,:,:])**2).mean(-1)
   if self.proto==3:
    dl=((v[:,:,None,6:]-self.shape[None,:,:,:18])**2).mean(-1)+.20;dr=((v[:,:,None,:18]-self.shape[None,:,:,6:])**2).mean(-1)+.20;d0=torch.minimum(d0,torch.minimum(dl,dr))
   a=a-d0.reshape(-1,H,3,2).amin(-1)
  g=.25+torch.sigmoid((z*self.gate).sum(-1)+self.gb);g=g*H/g.sum(1,keepdim=True);co=torch.tanh(a[:,:-1])*torch.tanh(a[:,1:]);logits=self.out(torch.cat([x[:,192:],(a*g[:,:,None]).flatten(1),co.flatten(1)],1));return (logits,a,z) if aux else logits

def get_strata(a,edges):
 phase=(a['t']//5000)%12; act=np.searchsorted(edges,a['x'][:,193]);session=(a['t']//21600000)%4;return (phase*5+act)*4+session

def train(name,proto,contrast,ms,epochs=10,hard=None):
 a=read(ms);mu=a['x'].mean(0);sd=a['x'].std(0).clip(.01);x=torch.from_numpy(np.clip((a['x']-mu)/sd,-8,8));y=torch.from_numpy(a['y'].astype('int64'));ww=torch.from_numpy(a['w'].astype('f4'));ww/=ww.mean();edges=np.quantile(a['x'][:,193],[.2,.4,.6,.8]);strata=get_strata(a,edges);pools={};positive=np.where(a['y']>0)[0]
 for s in np.unique(strata):
  ids=np.where((strata==s)&(a['y']==0))[0];pools[s]=ids
 if hard is not None:
  # frozen Jan-Feb teacher, only March-Apr scores for hard-negative mining
  teacher,tm,td=load(hard);p=np.zeros(len(a),dtype='f4');later=np.flatnonzero(a['t']>=1772323200000)
  with torch.no_grad():
   for j in range(0,len(later),4096):
    ix=later[j:j+4096];p[ix]=teacher(torch.from_numpy(np.clip((a['x'][ix]-tm)/td,-8,8))).softmax(1)[:,1:].sum(1).numpy()
  for s,ids in pools.items():
   jj=ids[p[ids]>0];
   if len(jj)>=4:pools[s]=jj[p[jj]>=np.quantile(p[jj],.65)]
  positive=positive[a['t'][positive]>=1772323200000]
 torch.manual_seed(2301);model=Model(proto);
 if proto>=2:
  with torch.no_grad():
   for d in range(3):
    ids=rng.choice(np.where(a['y']==d)[0],2,replace=False);model.shape[:,2*d:2*d+2,:]=x[ids,:192].reshape(2,H,K).transpose(0,1)
 opt=torch.optim.AdamW(model.parameters(),lr=.003,weight_decay=.001)
 for ep in range(epochs):
  perm=rng.permutation(len(a));losses=[]
  for j in range(0,len(a),2048):
   ids=perm[j:j+2048];o,local,z=model(x[ids],True);loss=(fn.cross_entropy(o,y[ids],reduction='none')*ww[ids]).mean()
   if contrast:
    pos=rng.choice(positive,size=256);neg=np.array([rng.choice(pools[strata[i]]) if len(pools[strata[i]]) else -1 for i in pos]);ok=neg>=0;pos=pos[ok];neg=neg[ok];op,ap,zp=model(x[pos],True);on,an,zn=model(x[neg],True);ip=torch.arange(len(pos));d=y[pos];sp=op[ip,d]-op[:,0];sn=on[ip,d]-on[:,0];rank=fn.softplus(.5-sp+sn).mean();lp=ap.gather(2,d[:,None,None].expand(-1,H,1)).squeeze(2)-ap[:,:,0];ln=an.gather(2,d[:,None,None].expand(-1,H,1)).squeeze(2)-an[:,:,0];localrank=fn.softplus(.25-lp+ln).mean();loss=loss+.20*rank+.07*localrank
   opt.zero_grad();loss.backward();opt.step();losses.append(loss.item())
  print(name,ep,round(float(np.mean(losses)),5),flush=True)
  if ep in (3,epochs-1):save(name,model,mu,sd)
 return model

def save(name,m,mu,sd):
 torch.save({'state':m.state_dict(),'proto':m.proto,'mu':mu,'sd':sd},P/f'{name}.pt');vals=[mu,sd,m.w,m.b,m.pr,m.local,m.lb,m.gate,m.gb,m.out.weight,m.out.bias]+([m.shape] if m.proto>=2 else []);np.savetxt(P/f'{name}.txt',np.concatenate([[int(m.proto)]]+[np.asarray(v.detach() if torch.is_tensor(v) else v).ravel() for v in vals]),fmt='%.10g')
def load(name):
 a=torch.load(P/f'{name}.pt',weights_only=False);m=Model(a['proto']);m.load_state_dict(a['state'],strict=False);m.eval();return m,a['mu'],a['sd']
if __name__=='__main__':
 name=sys.argv[1];cfg={'control':(0,0,range(1,5),8,None),'proto':(1,0,range(1,5),8,None),'contrast':(1,1,range(1,5),8,None),'teacher':(1,0,range(1,3),6,None),'hard':(1,1,range(1,5),8,'teacher'),'aligned':(2,0,range(1,5),7,None),'elastic':(3,0,range(1,5),7,None)};train(name,*cfg[name]);m,mu,sd=load(name);a=read([5]);ix=np.arange(0,len(a),max(1,len(a)//2048))[:2048];raw=a['x'][ix].copy()
 with torch.no_grad():
  p=m(torch.from_numpy(np.clip((raw-mu)/sd,-8,8))).softmax(1).numpy()[:,1:];q=m(torch.from_numpy(np.clip((a['x']-mu)/sd,-8,8))).softmax(1).numpy()
 import subprocess
 c=np.frombuffer(subprocess.check_output([str(P/'fixture'),str(P/f'{name}.txt')],input=raw.tobytes()),dtype='f4').reshape(-1,2);err=float(np.max(abs(c-p)));assert err<2e-6,(name,err);np.savez_compressed(P/f'{name}_fixture.npz',x=raw[:256],pred=p[:256]);print('parity',len(p),err,'May timing AUC',roc_auc_score(a['y']>0,q[:,1:].sum(1)), 'side AUC',roc_auc_score(a['y'][a['y']>0]==1,q[a['y']>0,1]/q[a['y']>0,1:].sum(1)),flush=True)
 np.save(P/f'{name}_may_sample.npy',q)
