"""Pooled, earlier-month-only training: evaluate access to next three scheduled offers at a common closure clock.
No future offer features enter the model. Counterfactual labels do not claim actual subsequent trading outcomes."""
from fit_cliff import *

def targets(m):
 a=load(m)
 if not len(a['x']):return a,np.empty((0,3)),np.empty(0,'i8'),np.empty(0,bool)
 q=R.qload(m);v=np.load(R.V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];t=q['t'][f];j=a['j'];side=s[a['g']];need=(np.where(side,q['b'][j],q['a'][j])/50.+q['a'][j]-q['b'][j]+2)/100.;bal=a['x'][:,7]+need
 k=np.searchsorted(t,a['mature'],'right');idx=k[:,None]+np.arange(3);valid=(idx[:,-1]<len(f));idx=np.minimum(idx,len(f)-1);ff=f[idx];valid&=t[idx[:,-1]]<=a['mature']+120000
 margin=(np.where(s[idx],q['b'][ff],q['a'][ff])/50.+q['a'][ff]-q['b'][ff]+2)/100.
 rc=bal[:,None]+a['close'][:,None]-margin;rh=bal[:,None]+a['hold'][:,None]-margin
 y=np.column_stack([(util(rc)-util(rh)).mean(1),((rc>=0).astype('i1')-(rh>=0).astype('i1')).mean(1),a['close']-a['hold']]);return a,y,t[idx[:,-1]],valid

def fit_pool(m):
 cut=R.qload(m)['t'][0];xs=[];ys=[];ws=[];nunique=0;excluded=0;stats=[]
 for k in range(3,m):
  a,y,end,valid=targets(k);ok=valid&(a['mature']<cut)&(end<cut);excluded+=int(len(ok)-ok.sum());g=a['g'][ok]
  if not len(g):continue
  w=1/np.bincount(g)[g];xs.append(a['x'][ok]);ys.append(y[ok]);ws.append(w);nunique+=len(np.unique(g));stats.append(dict(training_month=k,forward_month=m,events=int(ok.sum()),unique_trades=len(np.unique(g)),access_gain=int((y[ok,1]>0).sum()),access_loss=int((y[ok,1]<0).sum())))
 X=np.concatenate(xs);Y=np.concatenate(ys);w=np.concatenate(ws);w*=len(w)/w.sum();a,Z,end,valid=targets(m);nodes=[];roots=[];ends=[0];metrics=[];mods=[]
 def flatten(d):
  i=len(nodes);nodes.append(None)
  if 'leaf_value' in d:nodes[i]=[-1,0,0,0,d['leaf_value']]
  else:
   assert d['decision_type']=='<=';l=flatten(d['left_child']);r=flatten(d['right_child']);nodes[i]=[d['split_feature'],d['threshold'],l,r,0]
  return i
 for k in range(3):
  p=D/f'pool{m:02}_head{k}.txt';model=lgb.Booster(model_file=str(p)) if p.exists() else lgb.train(dict(objective='regression',verbosity=-1,num_threads=3,num_leaves=8,min_data_in_leaf=200,learning_rate=.12,lambda_l2=5,force_col_wise=True,deterministic=True,seed=42,max_bin=63),lgb.Dataset(X,label=Y[:,k],weight=w),num_boost_round=24);model.save_model(str(p));mods.append(model)
  for tree in model.dump_model()['tree_info']:roots.append(flatten(tree['tree_structure']))
  ends.append(len(roots));pr=model.predict(a['x'][valid],num_threads=3) if valid.any() else np.empty(0);metrics.append(dict(month=m,head=k,training=len(X),unique_training_trades=nunique,excluded=excluded,evaluation=len(pr),mae=float(np.abs(pr-Z[valid,k]).mean()) if len(pr) else np.nan,mean_prediction=float(pr.mean()) if len(pr) else np.nan,mean_observed=float(Z[valid,k].mean()) if len(pr) else np.nan))
 A=np.array(nodes,'f8');B=np.array(roots,'i4');E=np.array(ends,'i4');S.configure_cliff(A.ctypes.data,B.ctypes.data,E.ctypes.data,3,0);sample=a['x'][valid] if valid.any() else X;x=np.ascontiguousarray(sample[np.linspace(0,len(sample)-1,256,dtype=int)]);
 for k,model in enumerate(mods):assert np.max(abs(model.predict(x,num_threads=3)-np.array([S.test_score(k,z.ctypes.data) for z in x])))<1e-9
 R.atomic(D/f'pool_{m:02}.npz',nodes=A,roots=B,ends=E);R.N.save_csv(D/f'pool_fit_{m:02}.csv',pd.DataFrame(metrics));R.N.save_csv(D/f'pool_train_{m:02}.csv',pd.DataFrame(stats));print('POOL FIT',m,len(X),nunique,flush=True)
if __name__=='__main__':fit_pool(int(sys.argv[1]))
