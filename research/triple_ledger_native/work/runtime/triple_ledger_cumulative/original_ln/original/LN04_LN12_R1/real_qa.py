import pathlib as pl,subprocess,tempfile,json
import numpy as np,lightgbm as lgb
from pipeline import PROBE,SCORE,MODELS
P=pl.Path(__file__).resolve().parent
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);a=np.memmap(P/'month05.bin',dtype=Q,mode='r')
# Fixed quote prefix, and same prefix with future price perturbation (all prices shifted on suffix only).
with tempfile.TemporaryDirectory(dir=P) as td:
 p=pl.Path(td);n=100000;end=200000
 # avoid same-time truncation: compare all candidates in complete groups strictly before cut.
 a[:n].tofile(p/'prefix.bin');a[:end].tofile(p/'full.bin');b=a[:end].copy();b['b'][n:]+=10000;b['a'][n:]+=10000;b.tofile(p/'perturb.bin')
 def run(name,mode,dt):
  dest=p/f'{name}.{mode}';args=[str(P/'rebuild'),str(p/f'{name}.bin'),mode]
  if mode=='score':args.extend(str(P/'trained'/f'{x}.txt') for x in MODELS)
  with open(dest,'wb') as f:subprocess.run(args,stdout=f,check=True,stderr=subprocess.DEVNULL)
  return np.memmap(dest,dtype=dt,mode='r')
 pre=run('prefix','probe',PROBE);full=run('full','probe',PROBE);pert=run('perturb','probe',PROBE)
 k=len(pre);assert np.array_equal(pre,full[:k]) and np.array_equal(pre,pert[:k]);sc=run('prefix','score',SCORE);assert np.array_equal(pre['t'],sc['t']) and np.array_equal(pre['fill'],sc['fill']);errs={}
 for i,(name,col) in enumerate(MODELS.items()):
  model=lgb.Booster(model_file=str(P/'trained'/f'{name}.lgb'));pr=model.predict(np.ascontiguousarray(pre[col]),num_threads=1)[:,1:3];err=float(np.max(np.abs(pr-sc['p'][:,2*i:2*i+2])));assert err<1e-6;errs[name]=err
 receipt={'status':'PASS','real_quote_month':'May 2026','prefix_quote_count':n,'longer_quote_count':end,'identical_feature_records':k,'future_suffix_perturbation_cents':10000,'prediction_max_abs_error':errs}
 (P/'trained'/'real_causal_qa.json').write_text(json.dumps(receipt,indent=2));print(receipt,flush=True)
