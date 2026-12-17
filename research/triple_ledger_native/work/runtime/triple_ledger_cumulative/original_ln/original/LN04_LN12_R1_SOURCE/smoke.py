"""Synthetic engineering fixture only; no research model weights retained."""
import gzip,tempfile,pathlib,json
import numpy as np,lightgbm as lgb
from pipeline import compile_to,run,fit,choose,TRAIN,PROBE,SCORE,MODELS
rng=np.random.default_rng(421);base=1767225600000
with tempfile.TemporaryDirectory() as td:
 p=pathlib.Path(td);exe=compile_to(p);times=base+np.arange(24000,dtype=np.int64)*125;price=2600+np.cumsum(rng.normal(0,.025,len(times)))
 def write(name,n,perturb=False):
  with gzip.open(p/name,'wt') as f:
   f.write('time,time_msc,bid,ask\n')
   for i in range(n):
    b=price[i]+(3 if perturb and i>=12000 else 0);f.write(f'{times[i]//1000},{times[i]},{b:.2f},{b+.15:.2f}\n')
 write('full.gz',len(times));write('prefix.gz',12000);write('perturbed.gz',len(times),True)
 t=times[100::75];tar=np.c_[np.arange(len(t)),np.arange(len(t)),t,t+2000,np.where(np.arange(len(t))%2,1,-1)];np.savetxt(p/'target.txt',tar,fmt='%d')
 for k in ['full','prefix','perturbed']:run(exe,p/(k+'.gz'),'probe',[],p/(k+'.bin'))
 a=np.fromfile(p/'full.bin',PROBE);b=np.fromfile(p/'prefix.bin',PROBE);c=np.fromfile(p/'perturbed.bin',PROBE);assert np.array_equal(a[:len(b)],b) and np.array_equal(c[:len(b)],b)
 run(exe,p/'full.gz','train',[p/'target.txt'],p/'train.bin');rows=np.fromfile(p/'train.bin',TRAIN);assert np.isfinite(rows['struct']).all() and np.isfinite(rows['geom']).all()
 info=fit([p/'train.bin'],p,smoke=True);run(exe,p/'full.gz','score',[p/(n+'.txt') for n in MODELS],p/'score.bin');s=np.fromfile(p/'score.bin',SCORE);assert np.array_equal(a['fill'],s['fill']);errs={}
 for i,(name,col) in enumerate(MODELS.items()):
  m=lgb.Booster(model_file=str(p/(name+'.lgb')));pred=m.predict(a[col],num_threads=4)[:,1:];err=float(np.max(np.abs(pred-s['p'][:,2*i:2*i+2])));assert err<1e-6;errs[name]=err;assert 'status' in choose(s['fill'],s['p'][:,2*i:2*i+2],tar)
 print(json.dumps({'synthetic_only':True,'rows':len(a),'prefix_rows':len(b),'sampled_train_rows':len(rows),'classes':np.bincount(rows['y']).tolist(),'max_prediction_error':errs,'calibration_path_exercised':True,'weights_retained':False},indent=2))
