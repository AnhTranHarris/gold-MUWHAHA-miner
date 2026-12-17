import os,sys,pathlib,json,subprocess,concurrent.futures
os.environ['OMP_NUM_THREADS']='3';os.environ['OPENBLAS_NUM_THREADS']='1'
P=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'LN43'))
from prepare import *
from export import export
import lightgbm as lgb
from sklearn.metrics import roc_auc_score
P=pathlib.Path(__file__).resolve().parent;W=P.parent/'raw';M=P/'models';rng=np.random.default_rng(4445);D=np.dtype([('x','<f4',(58,)),('delta','<f4'),('type','<i4'),('group','<i4')]);O=np.dtype([('ord','<i8'),('age','<i8'),('request','<i8'),('mark','<i4'),('mae','<i4'),('status','<i4')]);counts=[]
for m in range(1,10):
 q,k,y,mp=load(m);t=q['t'][k['ord']-1];f=q['t'][k['ord']];g=(y['valid']==1)&(f-t<=2000)&(t%DAY>=300000)&(f%DAY<DAY-32000);parts=[]
 for block,n in [(2,2000),(3,2000),(0,900),(1,900)]:
  i=np.flatnonzero(g&(t//DAY%5==block));parts.append(rng.choice(i,min(n,len(i)),replace=False))
 j=np.concatenate(parts);k[j].tofile(W/f'44ikeys{m:02}.bin');np.fromfile(W/f'env{m:02}.bin',O).reshape(len(k),3)[j].tofile(W/f'44ibase{m:02}.bin');counts.append(len(j))
def run(m):
 subprocess.run([str(P/'intervention_sample'),str(W/f'month{m:02}.bin'),str(W/f'44ikeys{m:02}.bin'),str(W/f'44ibase{m:02}.bin'),str(W/f'44isample{m:02}.bin')],check=True)
with concurrent.futures.ThreadPoolExecutor(4) as ex:list(ex.map(run,range(1,10)))
a=np.concatenate([np.fromfile(W/f'44isample{m:02}.bin',D) for m in range(1,10)]);params=dict(verbosity=-1,num_threads=3,learning_rate=.075,num_leaves=23,min_data_in_leaf=180,feature_fraction=.9,lambda_l2=20,max_bin=63,seed=4445,force_col_wise=True,objective='regression');out=[];fitcounts={}
for i,name in enumerate(['early','late']):
 f=(a['type']==i)&(a['group']>=2);fitcounts[name]=int(f.sum());b=lgb.train(params,lgb.Dataset(a['x'][f],label=np.clip(a['delta'][f],-8,8)),num_boost_round=48);p=M/f'{name}.txt';b.save_model(str(p));export(p)
 for block in [0,1]:
  for pos in [0,1]:
   g=(a['type']==i)&(a['group']==block)&(a['x'][:,57]==pos);v=b.predict(a['x'][g],num_threads=3);y=a['delta'][g];out.append(dict(head=name,block=block,positive=pos,n=int(g.sum()),mean_delta=float(y.mean()),corr=float(np.corrcoef(v,y)[0,1]),auc=roc_auc_score(y>0,v),predicted_benefit_gt_5c=int((v>.05).sum()),actual_delta_pred_gt_5c=float(y[v>.05].mean()) if (v>.05).any() else None))
 print(name,fitcounts[name],flush=True)
pd.DataFrame(out).to_csv(P/'intervention_head_grade.csv',index=False);(P/'intervention_fit_receipt.json').write_text(json.dumps({'sample_paths':sum(counts),'rows':len(a),'fit_rows':fitcounts,'fit_day_mod':[2,3]},indent=2));print(pd.DataFrame(out).to_string(index=False),flush=True)
