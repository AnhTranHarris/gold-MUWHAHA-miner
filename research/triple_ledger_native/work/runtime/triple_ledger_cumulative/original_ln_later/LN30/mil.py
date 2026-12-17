"""Direct multiple-instance ledger-event objective. One reward per target bag, not one positive per quote.
Group construction and future fill timestamps are OFFLINE labels only. Inference uses source-only current/past features.
"""
from research import *
from sequence import Stream
FD=np.dtype([('t','<i8'),('fill','<i8'),('mask','<i4'),('x','<f4',(80,))])
class Multi(Stream):
 def __init__(self,m):
  super().__init__(m);self.raw=np.memmap(P.parent/'LN27/work'/f'features{m:02}.bin',dtype=FD,mode='r');assert np.array_equal(self.raw['t'],self.rt)
 def fx(self,ix,s):
  t=self.t[ix];j=np.searchsorted(self.raw['t'],t,side='right')-1;ok=j>=0;j=np.maximum(j,0);x=self.raw['x'][j].copy();x[~ok]=0;return np.ascontiguousarray(np.column_stack([self.x(ix,s),x]),dtype='f4')

def prepare():
 rng=np.random.default_rng(3034);st=[]
 for m in M:
  c=Multi(m);a=c.a;fit=(c.t//DAY%5!=0)&(c.f//DAY%5!=0)&(c.t%DAY>=5000)&(c.f%DAY<DAY-5000);_,dist=near(c.f,a);p,_=c.asof(c.t,c.ft,c.p);o,_=c.asof(c.t,c.ot,c.op);q=np.maximum(p.max((1,2)),o.max(1));top=q>=np.quantile(q[fit],.95)
  for side in (1,-1):
   z=np.flatnonzero(a[:,4]==side);k,d=near(c.f,a[z]);gid=z[k];pos=d<=1000;pr=np.where(pos,1.,np.where(dist<=4000,.16,np.where(top,.07,.004)));idx=np.flatnonzero(fit&(rng.random(len(c.t))<pr));g=np.where(pos[idx],gid[idx]+1000000*m,-1).astype('i8');w=(1/pr[idx]).astype('f4');name=f'{m:02}_{side}';out=W/f'mil_x_{name}.bin'
   with open(out,'wb') as f:
    for lo in range(0,len(idx),40000):c.fx(idx[lo:lo+40000],side).tofile(f)
   np.savez(W/f'mil_y_{name}.npz',gid=g,w=w);st.append(dict(month=m,side=side,rows=len(idx),positive_rows=int((g>=0).sum()),bags=len(np.unique(g[g>=0]))));print('MIL sample',st[-1],flush=True)
 pd.DataFrame(st).to_csv(R/'mil_training.csv',index=False)

def train():
 paths=sorted(W.glob('mil_y_*.npz'));assert len(paths)==18;n=sum(len(np.load(p)['gid']) for p in paths);x=np.empty((n,208),'f4');G=np.empty(n,'i8');WW=np.empty(n,'f4');at=0
 for p in paths:
  z=np.load(p);name=p.stem.removeprefix('mil_y_');y=z['gid'];x[at:at+len(y)]=np.memmap(W/f'mil_x_{name}.bin','f4',mode='r',shape=(len(y),208));G[at:at+len(y)]=y;WW[at:at+len(y)]=z['w'];at+=len(y)
 pos=G>=0;bg=np.flatnonzero(~pos);pi=np.flatnonzero(pos);_,groups=np.unique(G[pos],return_inverse=True);groups=groups.astype('i4');ng=int(groups.max())+1;print('MIL train',n,'unique target bags',ng,'positive',len(pi),flush=True)
 # Optimize -log P(at least one admission in each bag) + duplicate and background costs.
 # Diagonal Hessian approximation is positive and bounded; no target information in features.
 def objective(raw,ds):
  p=1/(1+np.exp(-np.clip(raw-4,-30,30)));g=(p*WW).astype('f8');h=(p*(1-p)*WW).astype('f8');pp=p[pi];logr=np.bincount(groups,weights=np.log1p(-np.minimum(pp,1-1e-12)),minlength=ng);r=np.exp(logr[groups]);r=np.minimum(r,1-1e-12);den=1-r
  g[pi]=-pp*r/den+.15*pp;h[pi]=np.maximum(-pp*(1-pp)*r/den+pp*pp*r/(den*den)+.15*pp*(1-pp),.02)
  return g,h
 p=dict(objective=objective,learning_rate=.10,num_leaves=63,max_depth=9,min_data_in_leaf=60,max_bin=63,num_threads=4,verbosity=-1,seed=3034,lambda_l2=4,deterministic=True,force_col_wise=True,boost_from_average=False)
 t0=time.monotonic();mod=lgb.train(p,lgb.Dataset(x,label=pos.astype('i1')),num_boost_round=80);mod.save_model(str(R/'mil.lgb'));(R/'mil_fit.json').write_text(json.dumps(dict(rows=n,bags=ng,positive_rows=len(pi),features=208,trees=mod.num_trees(),score_logit_offset=-4,duplicate_penalty=.15),indent=2));print('MIL fitted',time.monotonic()-t0,flush=True)

def score(m):
 c=Multi(m);mod=lgb.Booster(model_file=str(R/'mil.lgb'));out=np.empty((len(c.t),2),'f4');t0=time.monotonic()
 for j,s in enumerate((1,-1)):
  for lo in range(0,len(c.t),50000):
   hi=min(lo+50000,len(c.t));z=mod.predict(c.fx(np.arange(lo,hi),s),raw_score=True,num_threads=4);out[lo:hi,j]=1/(1+np.exp(-np.clip(z-4,-30,30)))
 np.savez(W/f'score_m_1000_{m:02}.npz',t=c.t,f=c.f,p=out);print('MIL scored',m,len(c.t),time.monotonic()-t0,flush=True)
if __name__=='__main__':
 if sys.argv[1]=='prepare':prepare()
 elif sys.argv[1]=='train':train()
 elif sys.argv[1]=='score':score(int(sys.argv[2]))
