"""Offline R46 teacher distillation. Inherited pre-September frozen samples and authentic prior-only received geometry.
No replay data, trades, future labels, or online fitting. Fixed independent mode models.
"""
import hashlib,json,os,sys,time
from pathlib import Path
import numpy as np
import torch
from torch import nn
from scipy.special import expit
torch.set_num_threads(1)
torch.set_num_interop_threads(1)
torch.use_deterministic_algorithms(True)
H=96;K=48
ROOT=Path(sys.argv[1]).resolve();OUT=Path(sys.argv[2]).resolve();OUT.mkdir(parents=True,exist_ok=True)
R=ROOT/'original_v11';PRIOR=Path(sys.argv[3]).resolve()
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def teacher(q,x,y,d,temp):
 out=np.empty((len(q),14),'f4')
 for l in range(0,len(q),512):
  p=q[l:l+512];dist=np.maximum(0,(p*p).sum(1)[:,None]+d[None,:]-2*p@x.T)
  w=np.exp(-np.minimum(80,(dist-dist.min(1)[:,None])/temp)).astype('f4');v=w@y
  for a,b,n in [(0,6,14),(6,9,15),(9,12,16),(12,14,17)]:v[:,a:b]/=np.maximum(v[:,n,None],1e-12)
  out[l:l+len(p)]=v[:,:14]
 return out
def adv(y):
 return .50*(y[:,1]-y[:,0])+.22*np.tanh(y[:,3]-y[:,2])+.16*(y[:,9]-y[:,6])+.07*np.tanh(y[:,10]-y[:,7])+.05*(y[:,13]-y[:,12])
def assess(ref,pred):
 d=pred-ref;a,b=adv(ref),adv(pred);strong=np.abs(a)>=.03
 return dict(n=len(ref),mae=np.abs(d).mean(0).tolist(),max_abs=np.abs(d).max(0).tolist(),p95=np.quantile(np.abs(d),.95,axis=0).tolist(),adv_mae=float(np.abs(a-b).mean()),direction_agreement=float(np.mean((a>0)==(b>0))),strong_direction_agreement=float(np.mean((a[strong]>0)==(b[strong]>0))) if np.any(strong) else None,strong_count=int(strong.sum()))
def gen(pool,n,rng):
 # Probe teacher on prior coordinates and interpolations, not new market labels.
 a=pool[rng.integers(len(pool),size=n)].copy();b=pool[rng.integers(len(pool),size=n)]
 kind=rng.integers(0,5,size=n);w=rng.uniform(0,.55,size=n).astype('f4')
 w[kind==0]=0;w[kind==1]*=.15;w[kind==4]*=.35
 a=a*(1-w[:,None])+b*w[:,None]
 scale=np.ones(n,'f4');k=kind>=2;scale[k]=rng.uniform(.5,1.45,k.sum()).astype('f4');a*=scale[:,None]
 jitter=np.array([.005,.025,.07,.11,.045],dtype='f4')[kind]
 a+=rng.normal(size=a.shape).astype('f4')*pool.std(0).clip(.025)*jitter[:,None]
 # Original coordinate bounds (tanh signed increments, activity summaries).
 return np.clip(a,-3.,3.).astype('f4')
class Student(nn.Module):
 def __init__(self):
  super().__init__();self.a=nn.Linear(136,H);self.b=nn.Linear(H,K);self.o=nn.Linear(K,14);self.skip=nn.Linear(136,14,bias=False)
 def forward(self,x):return self.o(torch.tanh(self.b(torch.tanh(self.a(x)))))+self.skip(x)
def decode(p):
 p=p.copy();p[:,[0,1,4,5,6,8,9,11,12,13]]=np.clip(p[:,[0,1,4,5,6,8,9,11,12,13]],0,1)
 p[:,4]=np.minimum(p[:,4],p[:,0]);p[:,5]=np.minimum(p[:,5],p[:,1]);p[:,8]=np.minimum(p[:,8],p[:,6]);p[:,11]=np.minimum(p[:,11],p[:,9])
 # Teacher perfect-positive conditional votes sum to one for nonzero support.
 s=np.maximum(1e-7,p[:,12]+p[:,13]);p[:,12:14]/=s[:,None]
 return p
def run(mode):
 rng=np.random.default_rng(461900+mode);torch.manual_seed(461900+mode)
 f=R/f'model_{mode}_9.npz'
 with np.load(f) as z:x=z['analog_x'];y=z['analog_y'];d=z['analog_norm'];t=z['analog_temp']
 # Earlier banks were fit before family 9; only feature coordinates, not labels,
 # used to expand domain of queries to the already authorized family-9 teacher.
 sources=[R/f'model_{mode}_{i}.npz' for i in range(2,10)]
 allq=np.unique(np.concatenate([np.load(p)['analog_x'] for p in sources]),axis=0)
 # Real-feature distribution comes from independent chronological source
 # prefixes. January–July for fitting; August for prior-only model selection.
 with np.load(PRIOR) as z:
  real=np.concatenate([z[f'm{i}'] for i in range(1,8)])
  vq=z['m8']
 trainq=np.vstack([real,allq,gen(allq,10000,rng)])
 target=teacher(trainq,x,y,d,t);want=teacher(vq,x,y,d,t)
 # A separate genuine Jan historical trajectory fixture stays out of training
 # and early stopping. January is not activated at runtime.
 with np.load(ROOT/'v11_fixture_capture.npz') as z:
  g=z['geo'];dt=z['r']['dt']
  assert int(dt.max())<1788220800000
  tr=g[:,:192].reshape(-1,8,8,3)
  fixture=np.column_stack([tr[:,:,:,:2].reshape(-1,128)*3,tr[:,:,:,2].mean(2)*.7]).astype('f4')
 fixref=teacher(fixture,x,y,d,t)
 mu=trainq.mean(0);sd=np.maximum(trainq.std(0),.04);ym=target.mean(0);ys=np.maximum(target.std(0),.008)
 tx=torch.from_numpy((trainq-mu)/sd);ty=torch.from_numpy((target-ym)/ys)
 vx=torch.from_numpy((vq-mu)/sd);vy=torch.from_numpy((want-ym)/ys)
 net=Student();opt=torch.optim.AdamW(net.parameters(),lr=.003,weight_decay=2e-5)
 # Train each labelled channel independently via standardized loss, with an
 # extra directional composite residual to prevent the R46 vote being diluted.
 tm=torch.from_numpy(ym);ts=torch.from_numpy(ys)
 def dir_t(y):
  return .50*(y[:,1]-y[:,0])+.22*torch.tanh(y[:,3]-y[:,2])+.16*(y[:,9]-y[:,6])+.07*torch.tanh(y[:,10]-y[:,7])+.05*(y[:,13]-y[:,12])
 advscale=max(.01,float(adv(target).std()))
 best=float('inf');state=None;bad=0;start=time.monotonic()
 epochs=160;batch=1024
 for ep in range(epochs):
  net.train()
  for ids in torch.randperm(len(tx)).split(batch):
   p=net(tx[ids]);v=ty[ids];loss=(p-v).square().mean()+.35*((dir_t(p*ts+tm)-dir_t(v*ts+tm))/advscale).square().mean()
   opt.zero_grad(set_to_none=True);loss.backward();opt.step()
  net.eval()
  with torch.no_grad():
   pred=net(vx);loss=float((pred-vy).square().mean()+.35*((dir_t(pred*ts+tm)-dir_t(vy*ts+tm))/advscale).square().mean())
  if loss<best-1e-6:
   best=loss;state={k:v.detach().clone() for k,v in net.state_dict().items()};bad=0
  else:bad+=1
  if ep in (55,105):opt.param_groups[0]['lr']*=.45
  if ep%40==0:print('mode',mode,'epoch',ep,'val',round(loss,5),'elapsed',round(time.monotonic()-start,1),flush=True)
  if bad>25 and ep>100:break
 net.load_state_dict(state);net.eval()
 def pred(q):
  with torch.no_grad():p=net(torch.from_numpy((q-mu)/sd)).numpy()*ys+ym
  return decode(p)
 # Remove normalization from runtime: fused into first and skip layers,
 # and output scaling fused into final and skip weights.
 a=state['a.weight'].numpy()/sd[None,:];ab=state['a.bias'].numpy()-a@mu
 b=state['b.weight'].numpy();bb=state['b.bias'].numpy()
 o=state['o.weight'].numpy()*ys[:,None];s=state['skip.weight'].numpy()*ys[:,None]/sd[None,:]
 ob=state['o.bias'].numpy()*ys+ym-s@mu
 weights=dict(a=a,ab=ab,b=b,bb=bb,o=o,ob=ob,s=s)
 out=OUT/f'analog_mode{mode}_family9.npz';np.savez_compressed(out,**{k:np.ascontiguousarray(v,'f4') for k,v in weights.items()})
 rec=dict(mode=mode,family=9,seed=461900+mode,train_queries=len(trainq),prior_unique=len(allq),validation_queries=len(vq),historical_fixture_count=len(fixture),epochs=ep+1,teacher_bytes=sum(v.nbytes for v in (x,y,d,t)),student_bytes=sum(v.nbytes for v in weights.values()),teacher_sha256=sha(f),prior_sources={p.name:sha(p) for p in sources},fixture_sha256=sha(ROOT/'v11_fixture_capture.npz'),artifact_sha256=sha(out),val=assess(want,pred(vq)),historical_fixture=assess(fixref,pred(fixture)),elapsed_seconds=time.monotonic()-start)
 print(json.dumps({k:rec[k] for k in ['mode','teacher_bytes','student_bytes','val','historical_fixture']},indent=2),flush=True)
 return rec
records=[run(m) for m in (0,1)]
(OUT/'training_receipt.json').write_text(json.dumps({'status':'offline_teacher_distillation_only','causal_cutoff_ms':1788220800000,'architecture':[136,H,K,14],'independent_modes':records,'no_september_queries':True,'prior_query_sha256':sha(PRIOR),'real_fit_months':[1,2,3,4,5,6,7],'real_validation_month':8,'no_runtime_fit':True},indent=2)+'\n')
