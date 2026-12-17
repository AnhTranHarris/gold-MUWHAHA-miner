import os
os.environ['OMP_NUM_THREADS']='3';os.environ['OPENBLAS_NUM_THREADS']='1'
from prepare import *
import lightgbm as lgb,concurrent.futures, pathlib, json,subprocess
from export import export
P=pathlib.Path(__file__).parent;W=P.parent/'raw';M=P/'models';rng=np.random.default_rng(4343);D=np.dtype([('x','<f4',(41,)),('d05','<f4'),('d15','<f4'),('barrier','<i4')]);counts=[]
for m in range(1,10):
 q,k,y,mp=load(m);t=q['t'][k['ord']-1];f=q['t'][k['ord']];g=(y['valid']==1)&(f-t<=2000)&(t%DAY>=120000)&(f%DAY<DAY-32000)&(t//DAY%5>=2);i=np.flatnonzero(g);n=min(len(i),3500);i=rng.choice(i,n,replace=False);k[i].tofile(W/f'evkeys{m:02}.bin');counts.append(n)
def run(m):
 subprocess.run([str(P/'event_sample'),str(W/f'month{m:02}.bin'),str(W/f'evkeys{m:02}.bin'),str(W/f'evsample{m:02}.bin')],check=True);return (W/f'evsample{m:02}.bin').stat().st_size//D.itemsize
with concurrent.futures.ThreadPoolExecutor(4) as ex:n=list(ex.map(run,range(1,10)))
a=np.concatenate([np.fromfile(W/f'evsample{m:02}.bin',D) for m in range(1,10)]);x=a['x'].copy();params=dict(verbosity=-1,num_threads=3,learning_rate=.08,num_leaves=23,min_data_in_leaf=220,feature_fraction=.85,lambda_l2=20.,max_bin=63,seed=4343,force_col_wise=True)
for name,y,mask,obj in [('short',a['d05'],np.ones(len(a),bool),'regression'),('long',a['d15'],np.ones(len(a),bool),'regression'),('barrier',(a['barrier']==1).astype('i4'),a['barrier']!=0,'binary')]:
 target=np.clip(y[mask],-5,5);b=lgb.train(dict(params,objective=obj),lgb.Dataset(x[mask],label=target),num_boost_round=48);p=M/f'{name}.txt';b.save_model(str(p));export(p)
print('event training',sum(counts),n,sum(n),flush=True);(P/'event_fit_receipt.json').write_text(json.dumps({'fit_paths':sum(counts),'per_month_paths':counts,'events':sum(n),'per_month_events':n,'barrier_resolved':int((a['barrier']!=0).sum())},indent=2))
