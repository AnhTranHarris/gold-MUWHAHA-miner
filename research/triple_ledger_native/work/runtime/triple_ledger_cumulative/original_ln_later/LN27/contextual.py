"""Cycle 2: state-conditional new-clock recognition; labels for missed parent opportunities
are offline only. The causal feature path reads frozen current/past scores and parent
proposal decisions, not matched target IDs or any future proposal.
"""
from admission import *
C=P.parent/'LN_COOP'; SPEC=[('16',2,8,'grid_selected.json','lattice'),('19',1,4,'graph_selected.json','graph'),('21',2,6,'selected.json','micro_supervised'),('25',0,2,'selectedctx.json','context50')]
CDT=np.dtype([('t','<i8'),('fill','<i8'),('mask','<i4'),('p','<f4',(4,)),('parent','<f4'),('pside','<i4')]);
class Context:
 def __init__(self,m):
  self.m=m;self.b=scores(m);self.f=load(m);self.d,self.ix=parent(m,self.b);self.pt=self.d.decision_time_msc.to_numpy('i8');self.pd=self.d.side.to_numpy('i4');self.auth=self.d.authority.to_numpy('i4');self.raw=[]
  for v,k,w,cfg,name in SPEC:
   b=np.memmap(C/v/f'raw{m:02}.bin',dtype=[('t','<i8'),('fill','<i8'),('p','<f4',(w,))],mode='r');s=json.loads((C/v/cfg).read_text());h=s[name]['h'] if v=='25' else next(q for q in s if q['name']==name)['hi'];corr=pd.read_csv(C/v/'phase_context_fit.csv').correction.to_numpy('f4') if v=='25' else None;self.raw.append((b,k,h,corr))
 def x(self,ix):
  t=self.b['t'][ix];parts=[self.f['x'][ix],self.b['p'][ix]]
  for b,k,h,corr in self.raw:
   at=b['t']
   def get(q):
    i=np.searchsorted(at,q,side='right')-1;valid=i>=0;i=np.maximum(0,i);pr=np.array(b['p'][i,2*k:2*k+2],dtype='f4');tt=at[i];
    if corr is not None:
     tot=pr.sum(1);z=corr[(tt//5000)%12]**.5;pr*= (z/(1-tot+z*tot))[:,None]
    pr[~valid]=0;return pr/h,np.where(valid,q-tt,60000),valid
   pr,age,valid=get(t);lag,_,_=get(t-1000);lag5,_,_=get(t-5000);parts.append(np.column_stack([pr,pr-lag,pr-lag5,np.log1p(age/1000.),valid]).astype('f4'))
  k=np.searchsorted(self.pt,t,side='left')-1;v=k>=0;k=np.maximum(k,0);age=np.where(v,t-self.pt[k],60000);pnow=np.searchsorted(self.pt,t);now=(pnow<len(self.pt))&(self.pt[np.minimum(pnow,len(self.pt)-1)]==t);parts.append(np.column_stack([np.log1p(age/1000.),np.where(v,self.pd[k],0),np.where(v,self.auth[k]+1,0),now]).astype('f4'))
  x=np.column_stack(parts).astype('f4');assert x.shape[1]==121 and np.isfinite(x).all();return x

def train_ctx():
 rng=np.random.default_rng(2703);xx=[];yy=[];nn=[];ww=[];px=[];py=[]
 for m in range(5,10):
  c=Context(m);b=c.b;a,leg=target(m);t=b['t'].copy();f=b['fill'].copy();y,role,idx=nearest(f,a,leg);h,_=match(c.d.fill_time_msc.to_numpy('i8'),c.pd,a);nv=np.where((idx>=0)&~h[np.maximum(idx,0)],y,0).astype('i1');prob=np.where(y>0,.45,1/45.);z=fitmask(t,f)&((b['mask']&3)>0)&(rng.random(len(y))<prob);i=np.flatnonzero(z);xx.append(c.x(i));yy.append(y[i]);nn.append(nv[i]);ww.append((1/prob[i]).astype('f4'))
  # At actual frozen parent decisions, new probability context is available. Labels only during fit.
  p=c.x(c.ix);pp=np.column_stack([p,c.pd,np.eye(6,dtype='f4')[c.auth]]).astype('f4');pf=c.d.fill_time_msc.to_numpy('i8');pym=np.zeros(len(pf),'i1')
  for s in [-1,1]:
   z=c.pd==s;ref=a[a[:,4]==s,2];k=np.searchsorted(ref,pf[z]-1000);pym[z]=(k<len(ref))&(ref[np.minimum(k,len(ref)-1)]<=pf[z]+1000)
  z=fitmask(c.pt,pf);px.append(pp[z]);py.append(pym[z]);print('context train',m,len(i),int((nv[i]>0).sum()),flush=True)
 x=np.concatenate(xx);y=np.concatenate(yy);nv=np.concatenate(nn);w=np.concatenate(ww);del xx,yy,nn,ww
 params=dict(objective='multiclass',num_class=3,learning_rate=.10,num_leaves=23,max_depth=6,min_data_in_leaf=100,max_bin=63,num_threads=4,verbosity=-1,seed=2703,feature_fraction=.9,lambda_l2=6,deterministic=True,force_col_wise=True)
 models={}
 for n,label in [('context_joint',y),('context_novel',nv)]:
  mod=lgb.train(params,lgb.Dataset(x,label=label,weight=w),num_boost_round=32);export(mod,n);models[n]=mod;print('trained',n,len(y),int((label>0).sum()),flush=True)
 x=np.concatenate(px);y=np.concatenate(py);par=dict(params,objective='binary');par.pop('num_class');m=lgb.train(par,lgb.Dataset(x,label=y),num_boost_round=60);export(m,'context_parent');models['context_parent']=m;(R/'context_fit.json').write_text(json.dumps(dict(event_rows=len(nv),novel_positive=int((nv>0).sum()),parent_rows=len(y),event_features=121,parent_features=128),indent=2));return models

def predict(models):
 for m in range(5,10):
  c=Context(m);b=c.b;pp=np.zeros(len(b),'f4');s=np.zeros(len(b),'i4');x=c.x(c.ix);pp[c.ix]=models['context_parent'].predict(np.column_stack([x,c.pd,np.eye(6,dtype='f4')[c.auth]]).astype('f4'),num_threads=4);s[c.ix]=c.pd
  dest=W/f'context{m:02}.bin';out=np.memmap(dest,dtype=CDT,mode='w+',shape=(len(b),));out['t']=b['t'];out['fill']=b['fill'];out['mask']=b['mask'];out['parent']=pp;out['pside']=s
  for lo in range(0,len(b),200000):
   hi=min(lo+200000,len(b));ix=np.arange(lo,hi);x=c.x(ix);out['p'][lo:hi,:2]=models['context_joint'].predict(x,num_threads=4)[:,1:];out['p'][lo:hi,2:]=models['context_novel'].predict(x,num_threads=4)[:,1:]
  out.flush();del out;print('context scored',m,len(b),flush=True)
if __name__=='__main__':train_ctx()
