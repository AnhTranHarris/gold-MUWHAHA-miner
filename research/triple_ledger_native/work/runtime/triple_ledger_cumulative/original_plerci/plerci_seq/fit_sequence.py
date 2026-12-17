"""Factorized joint monetary-event grammar and preceding-month economic heads.
Only hypothetical prefix branches are passed to inference, never observed future labels.
All quote and feature caches reused; month is the atomic checkpoint."""
from atlas_sequence import *
import lightgbm as lgb
PARENT=pathlib.Path('/tmp/plerci_next')
# State code 0=root; 1=D,2=U; 3..6 two-event prefix; 7..14 complete three-event strings.
# Censored paths represented as a separate first-stage state; no missing event treated as a stop.
PATHS=[[]]+[[int(c=='U') for c in s] for s in NAMES[1:15]]+[None]
def weights(ids):
 w=1/np.bincount(ids)[ids];return (w*len(w)/w.sum()).astype('f4')
def features(m,a,z):
 base,_=S.wide(m,a);return np.ascontiguousarray(np.column_stack([base,z['x']]),dtype='f4')
def maturity(m,b):
 v=np.load(S.V/f'execution_{m-1:02}.npz');q=S.qload(m);prev=S.qload(m-1);end=np.maximum.reduce([v[f'hft07_hft09_{l}'][:,4] for l in [0,250,1000]]);# ensure both fixed horizon and parent execution observed before next month
 deadline=prev['t'][v['fill_ordinal'][b['i']]]+26500
 return b['valid'].astype(bool)&(end[b['i']]<q['t'][0])&(deadline<q['t'][0])
# Stage conditional label tables (0 stop,1 down,2 up,3 censored first stage).
TAB=[]
for d in range(3):
 tab=np.full((16,2),-1,'i4')
 for c,p in enumerate(PATHS):
  if p is None:
   if d==0:tab[c]=[0,3]
   continue
  if len(p)<d:continue
  v=0
  for z in p[:d]:v=v*2+1+z
  tab[c]=[v,0 if len(p)==d else 1+p[d]]
 TAB.append(tab)
def fit_m(m):
 report=D/f'fit_{m:02}.csv';cache=T/f'forecast{m:02}.npz'
 if cache.exists() and report.exists():return
 # Stage-specific cache avoids retraining completed probability models after interruption.
 a,b=S.stressdata(m),S.stressdata(m-1);sa,sb=load(m),load(m-1);A,B=features(m,a,sa),features(m-1,b,sb);valid=maturity(m,b);Y=sb['y'][:,2];Ytest=sa['y'][:,2];sel=a['valid'].astype(bool);wt=weights(b['i'][valid]);rows=[]
 # one factorized model per depth; all preceding-month eligible anchors, no sampling
 probfile=T/f'prob{m:02}.npz'
 if probfile.exists():probs=np.load(probfile)['prob']
 else:
  probs=np.zeros((len(A),16),'f4');branch={0:np.ones(len(A),'f4')};models=[]
  for d in range(3):
   tab=TAB[d][Y];tr=valid&(tab[:,0]>=0);X=np.column_stack([B[tr],tab[tr,0]]).astype('f4');num=4 if d==0 else 3
   model_path=D/f'm{m:02}_transition{d}.txt'
   model=lgb.Booster(model_file=str(model_path)) if model_path.exists() else lgb.train(dict(objective='multiclass',num_class=num,verbosity=-1,num_threads=3,learning_rate=.15,num_leaves=24,min_data_in_leaf=200,lambda_l2=4,force_col_wise=True,seed=42,deterministic=True,max_bin=63),lgb.Dataset(X,label=tab[tr,1],weight=weights(b['i'][tr])),num_boost_round=12)
   model.save_model(str(D/f'm{m:02}_transition{d}.txt'));nxt={}
   for c,p in branch.items():
    Z=np.column_stack([A,np.full(len(A),c,'f4')]);r=model.predict(Z,num_threads=3).astype('f4');probs[:,c]=p*r[:,0]
    if d==0:probs[:,15]=p*r[:,3]
    for k in (0,1):
     child=c*2+1+k
     if d==2:probs[:,child]=p*r[:,k+1]
     else:nxt[child]=p*r[:,k+1]
   branch=nxt;print('TRANSITION',m,d,int(tr.sum()),flush=True)
  S.atomic(probfile,prob=probs)
 assert np.max(abs(probs.sum(1)-1))<1e-5 and np.min(probs)>=0
 # comparison empirical prior distribution (parent balanced) and state-stratified empirical baseline
 base=np.bincount(Y[valid],weights=wt,minlength=16);base/=base.sum();freq=np.maximum(base,1e-9);one=np.eye(16,dtype='f4')[Ytest[sel]];pr=probs[sel];rows.append(dict(month=m,model='joint_grammar',train=int(valid.sum()),excluded=int(b['valid'].sum()-valid.sum()),evaluation=int(sel.sum()),brier=float(((pr-one)**2).sum(1).mean()),logloss=float(-np.log(np.maximum(pr[np.arange(len(pr)),Ytest[sel]],1e-9)).mean()),empirical_brier=float(((freq-one)**2).sum(1).mean()),empirical_logloss=float(-np.log(freq[Ytest[sel]]).mean())))
 for k in range(16):rows.append(dict(month=m,model='sequence_'+NAMES[k],evaluation=int(sel.sum()),observed=float((Ytest[sel]==k).mean()),predicted=float(pr[:,k].mean())))
 # Direct economics with new observed sequence histories; cooperative heads additionally receive truly OOT forecasts.
 parent=dict(np.load(PARENT/f'next{m:02}.npz'));assert np.array_equal(parent['j'],a['j']);orig=parent['pred'][:,0];y=b['y'];g=(y[:,:3]-y[:,3:6]).mean(1);benefit=(np.minimum(y[:,:3],0)-np.minimum(y[:,3:6],0)).mean(1);reg=np.maximum(y[:,3:6]-y[:,:3],0)*(y[:,3:6]>=5);reg=reg.mean(1);targets=[g,benefit,reg];cur=a['y'];gt=(cur[:,:3]-cur[:,3:6]).mean(1);bt=(np.minimum(cur[:,:3],0)-np.minimum(cur[:,3:6],0)).mean(1);rt=(np.maximum(cur[:,3:6]-cur[:,:3],0)*(cur[:,3:6]>=5)).mean(1)
 variants=[('direct',B,A)];prior=T/f'forecast{m-1:02}.npz'
 if prior.exists():
  prev=np.load(prior)['prob'];assert len(prev)==len(B);variants.append(('joint',np.column_stack([B,prev]),np.column_stack([A,probs])))
 outputs={'prob':probs,'j':a['j']}
 for name,X,Z in variants:
  out=orig.copy();w=weights(b['i'][valid]);p0=[]
  for k,targ in enumerate(targets):
   model_path=D/f'm{m:02}_{name}_head{k}.txt';model=lgb.Booster(model_file=str(model_path)) if model_path.exists() else S.lgb_fit(np.ascontiguousarray(X[valid]),targ[valid],w,rounds=26);model.save_model(str(model_path));p0.append(model.predict(Z,num_threads=3).astype('f4'));print('ECON',m,name,k,flush=True)
  out[:,:2]=np.column_stack(p0[:2]);# separate high-value regret estimate, preserve parent latency deviations
  if name=='joint':out[:,51:54]=np.maximum(0,np.maximum(0,p0[2])[:,None]+orig[:,51:54]-orig[:,51:54].mean(1)[:,None])
  outputs[name]=out[:,[0,1,51,52,53]].copy()
  for k,targ in enumerate([gt,bt,rt]):rows.append(dict(month=m,model=f'{name}_economic_{k}',evaluation=int(sel.sum()),mae=float(np.abs(p0[k][sel]-targ[sel]).mean()),bias=float((p0[k][sel]-targ[sel]).mean())))
 S.atomic(cache,**outputs);pd.DataFrame(rows).to_csv(report,index=False);print('FIT_DONE',m,len(A),flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[1:]):fit_m(m)
