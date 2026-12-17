"""LN28 experimental state-conditioned candidate competition; historical development only.
All runtime features are observed at or before decision time. Fill timestamps and ledger IDs are label/grading metadata only.
"""
import sys,os
from pathlib import Path
P=Path(__file__).resolve().parent; R=P/'results'; W=P/'work'; L=P.parent/'LN27'; sys.path.insert(0,str(L))
from selective import SCT,Context,calblock,fitmask,target,match,sha,DAY
import numpy as np,pandas as pd,numba as nb,lightgbm as lgb,json,hashlib,zipfile,subprocess
POL=['LN26C','LN27_best','LN27_balanced','LN27_robust','factor']
def baseline(m,k):
 p=P.parent/'LN26/results/full'/f'full_best_{m:02}.csv.gz' if k==0 else L/'results'/f'{POL[k]}_{m:02}.csv.gz';return pd.read_csv(p)
def verify():
 z=L/'LN27_PREDICTIVE_OPPORTUNITY_GENERATION_20261126.zip';pins={str(z.relative_to(P.parent)):sha(z)}
 with zipfile.ZipFile(z) as f:
  ma=json.loads(f.read('MANIFEST.json'));assert f.testzip() is None and all(hashlib.sha256(f.read(n)).hexdigest()==v and sha(L/n)==v for n,v in ma.items())
 for m in range(5,10):
  for path in [L/'work'/f'selective{m:02}.bin',L/'work'/f'features{m:02}.bin',L/'work'/f'scores{m:02}.bin',P.parent/'LN_FULL_RECONSTRUCTION'/f'target{m:02}.txt',P.parent/'LN26/results/full'/f'full_best_{m:02}.csv.gz']:
   pins[str(path.relative_to(P.parent))]=sha(path)
 for path in P.parent.glob('R9_*OUTCOME*20261122.zip'):pins[str(path.relative_to(P.parent))]=sha(path)
 (R/'source_pins.json').write_text(json.dumps(pins,indent=2));print('verified parent manifest',len(ma),'input fingerprints',len(pins),flush=True)
class Month:
 def __init__(self,m):
  self.m=m;self.c=Context(m);self.b=np.memmap(L/'work'/f'selective{m:02}.bin',dtype=SCT,mode='r');b=self.b;t=b['t'];self.t=t;self.f=b['fill'];self.ref,self.leg=target(m);self.flags=np.zeros((len(t),5),np.int8);self.bases=[];self.hits=[];self.missing=[]
  for k in range(5):
   d=baseline(m,k);self.bases.append(d);h,_=match(d.fill_time_msc.to_numpy('i8'),d.side.to_numpy('i1'),self.ref);self.hits.append(h);tt=d.decision_time_msc.to_numpy('i8');ix=np.searchsorted(t,tt);good=(ix<len(t))&(t[np.minimum(ix,len(t)-1)]==tt);self.missing.append(int((~good).sum()));assert k==4 or good.all();ix=ix[good];assert np.array_equal(self.f[ix],d.fill_time_msc.to_numpy('i8')[good]);self.flags[ix,k]=d.side.to_numpy('i1')[good]
  self.union=np.any(self.hits[:4],axis=0);self.fullix=np.searchsorted(self.c.b['t'],t);assert np.array_equal(self.c.b['t'][self.fullix],t)
  v=np.maximum(b['p'][:,:2],b['orig'][:,2:4]);self.keep=np.flatnonzero((v.max(1)>=.09)|np.any(self.flags!=0,axis=1));self.baseage=[];self.baseside=[]
  for k in range(5):
   ix=np.flatnonzero(self.flags[:,k]);self.baseage.append(t[ix]);self.baseside.append(self.flags[ix,k]);
  print('pool',m,len(t),len(self.keep),'missing factor',self.missing[-1],flush=True)
 def x(self,ix,side):
  b=self.b;t=self.t[ix];ix=np.asarray(ix);side=np.broadcast_to(side,len(ix));s=(side<0).astype('i8');ar=np.arange(len(ix));pr=b['p'][ix];o=b['orig'][ix];both=np.column_stack([pr,o,b['parent'][ix],b['pside'][ix]*side]);flag=self.flags[ix]*side[:,None];parts=[self.c.x(self.fullix[ix]),both,flag,side[:,None],np.column_stack([pr[ar,s],pr[ar,1-s],pr[ar,s+2],pr[ar,3-s],o[ar,s],o[ar,1-s],o[ar,s+2],o[ar,3-s]])]
  for dt in (1000,4000,12000):
   j=np.searchsorted(self.t,t-dt,side='right')-1;ok=j>=0;j=np.maximum(j,0);q=b['p'][j];q[~ok]=0;parts.append(np.column_stack([pr[ar,s]-q[ar,s],pr[ar,1-s]-q[ar,1-s],pr[ar,s+2]-q[ar,s+2],np.log1p(np.where(ok,(t-self.t[j])/1000.,60))]))
  for tt,ds in zip(self.baseage,self.baseside):
   j=np.searchsorted(tt,t,side='left')-1;ok=j>=0;j=np.maximum(j,0);parts.append(np.column_stack([np.log1p(np.where(ok,(t-tt[j])/1000.,60)),np.where(ok,ds[j]*side,0)]))
  x=np.column_stack(parts).astype('f4');assert np.isfinite(x).all();return x
 def labels(self,ix,s):
  t=self.t[ix];f=self.f[ix];a=self.ref;inds=np.flatnonzero(a[:,4]==s);tt=a[inds,2];j=np.searchsorted(tt,f);j0=np.maximum(0,j-1);j1=np.minimum(len(tt)-1,j);j=np.where(abs(tt[j0]-f)<=abs(tt[j1]-f),j0,j1);hit=abs(tt[j]-f)<=1000;id=inds[j];nov=hit&~self.union[id]
  k=np.searchsorted(a[:,2],t+2000);wait=(k<len(a))&(a[np.minimum(k,len(a)-1),2]<=t+8000)
  return hit.astype('i1'),nov.astype('i1'),wait.astype('i1'),id

def export(model,name):
 d=model.dump_model();rows=[f"{d['num_class']} {len(d['tree_info'])}"]
 for tr in d['tree_info']:
  nodes=[]
  def rec(n):
   j=len(nodes);nodes.append(None)
   if 'leaf_value' in n:nodes[j]=(-1,0,0,1,n['leaf_value'])
   else:
    l=rec(n['left_child']);r=rec(n['right_child']);nodes[j]=(n['split_feature'],l,r,int(n['default_left']),n['threshold'])
   return j
  rec(tr['tree_structure']);rows.append(str(len(nodes)));rows.extend(' '.join(map(str,z)) for z in nodes)
 (R/(name+'.txt')).write_text('\n'.join(rows)+'\n');model.save_model(str(R/(name+'.lgb')))
def fit():
 rng=np.random.default_rng(2801);xx=[];yy=[];nn=[];hh=[];ww=[];stats=[]
 for m in range(5,10):
  c=Month(m);ix=c.keep;eligible=fitmask(c.t[ix],c.f[ix]);
  for side in (1,-1):
   y,n,h,ids=c.labels(ix,side);flag=np.any(c.flags[ix,:4]==side,axis=1);prob=np.where(flag,1.,np.where(y>0,.6,.12));z=eligible&(rng.random(len(ix))<prob);j=ix[z];xx.append(c.x(j,side));yy.append(y[z]);nn.append(n[z]);hh.append(h[z]);ww.append((1/prob[z]).astype('f4'));stats.append(dict(month=m,side=side,rows=len(j),positive=int(y[z].sum()),novel=int(n[z].sum()),hazard=int(h[z].sum())))
  del c
 x=np.concatenate(xx);y=np.concatenate(yy);n=np.concatenate(nn);h=np.concatenate(hh);w=np.concatenate(ww);del xx,yy,nn,hh,ww
 print('training',x.shape,flush=True);pars=dict(objective='binary',learning_rate=.12,num_leaves=23,max_depth=6,min_data_in_leaf=120,max_bin=63,num_threads=4,verbosity=-1,seed=2801,lambda_l2=6,feature_fraction=.85,force_col_wise=True,deterministic=True)
 for name,lab,rounds in [('correct',y,64),('novel',n,48),('wait',h,36)]:
  mod=lgb.train(pars,lgb.Dataset(x,label=lab,weight=w),num_boost_round=rounds);export(mod,name);print('fitted',name,mod.num_trees(),flush=True)
 (R/'fit.json').write_text(json.dumps(dict(features=x.shape[1],rows=len(y),stats=stats,params=pars,heads={'correct':64,'novel':48,'wait':36}),indent=2))
D=np.dtype([('t','<i8'),('f','<i8'),('flags','i1',(5,)),('p','<f4',(2,3)),('prior','<f4',(2,)),('role','<f4')]);
def score():
 models=[lgb.Booster(model_file=str(R/(n+'.lgb'))) for n in ('correct','novel','wait')];receipt=[]
 for m in range(5,10):
  c=Month(m);ix=c.keep;out=np.zeros(len(ix),D);out['t']=c.t[ix];out['f']=c.f[ix];out['flags']=c.flags[ix];out['prior']=.6*c.b['p'][ix,:2]+.4*c.b['p'][ix,2:4];out['role']=c.b['orig'][ix,4];width=models[0].num_feature();error=0.;k=min(1000,len(ix));
  for a,s in enumerate((1,-1)):
   for lo in range(0,len(ix),40000):
    hi=min(len(ix),lo+40000);x=c.x(ix[lo:hi],s);assert x.shape[1]==width;raw=subprocess.check_output([str(W/'score'),str(width),*[str(R/(n+'.txt')) for n in ('correct','novel','wait')]],input=x.tobytes());out['p'][lo:hi,a]=np.frombuffer(raw,'f4').reshape(-1,3)
   q=c.x(ix[:k],s);assert np.array_equal(q,c.x(ix[:k+1],s)[:k]);py=np.column_stack([md.predict(q,num_threads=4) for md in models]);error=max(error,float(np.max(abs(py-out['p'][:k,a]))));assert error<1e-6
  out.tofile(W/f'm{m:02}.bin');receipt.append(dict(month=m,candidates=len(ix),parity=2*k,error=error,missing_factor=c.missing[-1]));print('scored',receipt[-1],flush=True)
 (R/'score_qa.json').write_text(json.dumps(receipt,indent=2))
if __name__=='__main__':
 if sys.argv[1]=='fit':verify();fit()
 elif sys.argv[1]=='score':score()
