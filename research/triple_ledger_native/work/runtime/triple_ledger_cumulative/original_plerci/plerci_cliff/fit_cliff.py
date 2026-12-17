from run import *
import lightgbm as lgb

def load(m):
 fs=sorted(T.glob(f'train_2026-{m:02}-*.npz'));
 if not fs:return dict(x=np.empty((0,F),'f4'),close=np.empty(0),hold=np.empty(0),g=np.empty(0,'i4'),j=np.empty(0,'i4'),ready=np.empty(0,'i4'),mature=np.empty(0,'i8'))
 zs=[dict(np.load(f)) for f in fs];return {k:np.concatenate([z[k] for z in zs]) for k in zs[0]}
def util(r):return np.where(r>=0,np.log1p(np.maximum(r,0)),r)
def fit(m):
 out=D/f'model_{m:02}.npz';prev=load(m-1);cur=load(m);cut=R.qload(m)['t'][0];ok=prev['mature']<cut; X=prev['x'][ok];c=prev['close'][ok];h=prev['hold'][ok];res=X[:,7];g=prev['g'][ok];w=1/np.bincount(g)[g];w*=len(w)/w.sum();Y=[util(res+c)-util(res+h),np.maximum(-res-h,0)-np.maximum(-res-c,0),c-h];r=cur['x'][:,7];C0,H0=cur['close'],cur['hold'];Z=[util(r+C0)-util(r+H0),np.maximum(-r-H0,0)-np.maximum(-r-C0,0),C0-H0];nodes=[];roots=[];ends=[0];metrics=[]
 def flatten(d):
  i=len(nodes);nodes.append(None)
  if 'leaf_value' in d:nodes[i]=[-1,0,0,0,d['leaf_value']]
  else:
   assert d['decision_type']=='<=' and d['missing_type'] in ('None','NaN','Zero');l=flatten(d['left_child']);r=flatten(d['right_child']);nodes[i]=[d['split_feature'],d['threshold'],l,r,0]
  return i
 mods=[]
 for k,y in enumerate(Y):
  p=D/f'm{m:02}_head{k}.txt';model=lgb.Booster(model_file=str(p)) if p.exists() else lgb.train(dict(objective='regression',verbosity=-1,num_threads=3,num_leaves=8,min_data_in_leaf=200,learning_rate=.12,lambda_l2=5,force_col_wise=True,deterministic=True,seed=42,max_bin=63),lgb.Dataset(X,label=y,weight=w),num_boost_round=24);model.save_model(str(p));mods.append(model)
  for tree in model.dump_model()['tree_info']:roots.append(flatten(tree['tree_structure']))
  ends.append(len(roots));pr=model.predict(cur['x'],num_threads=3) if len(cur['x']) else np.empty(0);metrics.append(dict(month=m,head=k,training=len(X),unique_training_trades=len(np.unique(g)),excluded=int((~ok).sum()),evaluation=len(pr),mae=float(np.abs(pr-Z[k]).mean()),mean_prediction=float(pr.mean()),mean_observed=float(Z[k].mean())))
 a=np.array(nodes,'f8');b=np.array(roots,'i4');e=np.array(ends,'i4');S.configure_cliff(a.ctypes.data,b.ctypes.data,e.ctypes.data,1,0);sample=cur['x'] if len(cur['x']) else X;ix=np.linspace(0,len(sample)-1,256,dtype=int);x=np.ascontiguousarray(sample[ix]);
 for k,model in enumerate(mods):
  expected=model.predict(x,num_threads=3);actual=np.array([S.test_score(k,z.ctypes.data) for z in x]);assert np.max(abs(expected-actual))<1e-9
 R.atomic(out,nodes=a,roots=b,ends=e);R.N.save_csv(D/f'fit_{m:02}.csv',pd.DataFrame(metrics));print('FIT',m,len(X),len(np.unique(g)),len(cur['x']),flush=True)
if __name__=='__main__':fit(int(sys.argv[1]))
