"""Cycle D: cause-specific competing risks (first/subsequent) and imminent displacement risk.
Future reference outcomes are supervised labels only. No future events in features or admission.
"""
from research import *

def fit_role():
 rng=np.random.default_rng(2804);xs=[];lab=[];weights=[];rows=[]
 for m in range(5,10):
  c=Month(m);ix=c.keep;t=c.t[ix];f=c.f[ix];eligible=fitmask(t,f)&(t%DAY<DAY-10000)
  # The imminent target must lie outside the current candidate's +/-1s matching interval;
  # and within a 3.5s admission competition horizon from decision time.
  j=np.searchsorted(c.ref[:,2],np.maximum(t+1000,f+1001));imminent=(j<len(c.ref))&(c.ref[np.minimum(j,len(c.ref)-1),2]<=t+3500)
  for s in (1,-1):
   y,n,h,id=c.labels(ix,s);first=y*(c.leg[id]==1);sub=y*(c.leg[id]>1);supported=np.any(c.flags[ix,:4]==s,axis=1)
   prob=np.where(supported,1.,np.where(sub>0,.9,np.where(first>0,.55,.1)));z=eligible&(rng.random(len(ix))<prob);i=ix[z];xs.append(c.x(i,s));lab.append(np.column_stack([first[z],sub[z],imminent[z]]).astype('i1'));weights.append((1/prob[z]).astype('f4'));rows.append(dict(month=m,side=s,rows=int(z.sum()),first=int(first[z].sum()),subsequent=int(sub[z].sum()),imminent=int(imminent[z].sum())))
  del c
 x=np.concatenate(xs);y=np.concatenate(lab);w=np.concatenate(weights);del xs,lab,weights
 pars=dict(objective='binary',learning_rate=.12,num_leaves=23,max_depth=6,min_data_in_leaf=120,max_bin=63,num_threads=4,verbosity=-1,seed=2804,lambda_l2=6,feature_fraction=.85,force_col_wise=True,deterministic=True)
 names=['first','subsequent','imminent'];print('role fit',x.shape,flush=True)
 for j,n in enumerate(names):
  md=lgb.train(pars,lgb.Dataset(x,label=y[:,j],weight=w),num_boost_round=48);export(md,n);print('fitted',n,md.num_trees(),flush=True)
 (R/'role_fit.json').write_text(json.dumps(dict(features=x.shape[1],rows=len(y),stats=rows,params=pars,trees=48,embargo_ms=10000),indent=2))

def score_role():
 names=['first','subsequent','imminent'];models=[lgb.Booster(model_file=str(R/(n+'.lgb'))) for n in names];receipt=[]
 for m in range(5,10):
  c=Month(m);ix=c.keep;b=np.fromfile(W/f'm{m:02}.bin',D);assert np.array_equal(b['t'],c.t[ix]);out=np.empty((len(ix),2,3),'f4');error=0.;k=1000;width=models[0].num_feature()
  for a,s in enumerate((1,-1)):
   for lo in range(0,len(ix),40000):
    hi=min(len(ix),lo+40000);x=c.x(ix[lo:hi],s);out[lo:hi,a]=np.column_stack([md.predict(x,num_threads=4) for md in models]).astype('f4')
   q=c.x(ix[:k],s);p=np.frombuffer(subprocess.check_output([str(W/'score'),str(width),*[str(R/(n+'.txt')) for n in names]],input=q.tobytes()),'f4').reshape(-1,3);error=max(error,float(np.max(abs(p-out[:k,a]))));assert error<1e-6
  np.save(W/f'role{m:02}.npy',out);receipt.append(dict(month=m,candidates=len(ix),parity=2*k,error=error));print('role scored',receipt[-1],flush=True)
 (R/'role_score_qa.json').write_text(json.dumps(receipt,indent=2))
if __name__=='__main__':
 if sys.argv[1]=='fit':fit_role()
 else:score_role()
