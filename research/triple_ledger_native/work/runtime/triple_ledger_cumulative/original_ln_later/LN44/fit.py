import sys,os,pathlib,json,subprocess,concurrent.futures
os.environ['OMP_NUM_THREADS']='3';os.environ['OPENBLAS_NUM_THREADS']='1'
P=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'LN43'))
from prepare import *
from export import export
import lightgbm as lgb
from sklearn.metrics import roc_auc_score,mean_squared_error
P=pathlib.Path(__file__).resolve().parent;W=P.parent/'raw';M=P/'models';rng=np.random.default_rng(4444);D=np.dtype([('x','<f4',(58,)),('delta','<f4'),('cause','<i4'),('stage','<i4'),('group','<i4')]); counts=[]
for m in range(1,10):
 q,k,y,mp=load(m);t=q['t'][k['ord']-1];f=q['t'][k['ord']];g=(y['valid']==1)&(f-t<=2000)&(t%DAY>=300000)&(f%DAY<DAY-32000);parts=[]
 for block,n in [(2,1000),(3,1000),(0,500),(1,500)]:
  i=np.flatnonzero(g&(t//DAY%5==block));parts.append(rng.choice(i,min(n,len(i)),replace=False))
 j=np.concatenate(parts);k[j].tofile(W/f'44samplekeys{m:02}.bin');counts.append(len(j))
def run(m):
 subprocess.run([str(P/'sample'),str(W/f'month{m:02}.bin'),str(W/f'44samplekeys{m:02}.bin'),str(W/f'44sample{m:02}.bin')],check=True)
with concurrent.futures.ThreadPoolExecutor(4) as ex:list(ex.map(run,range(1,10)))
a=np.concatenate([np.fromfile(W/f'44sample{m:02}.bin',D) for m in range(1,10)]);fit=a['group']>=2;print('sample rows',len(a),'fit',fit.sum(),flush=True);params=dict(verbosity=-1,num_threads=3,learning_rate=.09,num_leaves=23,min_data_in_leaf=220,feature_fraction=.9,lambda_l2=15,max_bin=63,seed=4444,force_col_wise=True);out=[]
for name,y,obj in [('up',(a['cause']==1).astype(int),'binary'),('down',(a['cause']==-1).astype(int),'binary'),('gain',a['delta'],'regression')]:
 b=lgb.train(dict(params,objective=obj),lgb.Dataset(a['x'][fit],label=np.clip(y[fit],-5,5)),num_boost_round=24);p=M/f'{name}.txt';b.save_model(str(p));export(p)
 for block in [0,1]:
  for pos in [0,1]:
   g=(a['group']==block)&(a['x'][:,57]==pos);v=b.predict(a['x'][g],num_threads=3);out.append(dict(head=name,block=block,positive_state=pos,n=int(g.sum()),mean_prediction=float(v.mean()),mean_label=float(y[g].mean()),score=float(roc_auc_score(y[g],v) if obj=='binary' else mean_squared_error(y[g],v)**.5)))
 print(name,flush=True)
pd.DataFrame(out).to_csv(P/'head_grade.csv',index=False);(P/'fit_receipt.json').write_text(json.dumps({'sample_paths':sum(counts),'rows':len(a),'fit_rows':int(fit.sum()),'fit_day_mod':[2,3]},indent=2));print(pd.DataFrame(out).to_string(index=False),flush=True)
