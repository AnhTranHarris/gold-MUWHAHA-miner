import pathlib as pl,subprocess,concurrent.futures,json,time,os
import numpy as np,pandas as pd
from pipeline import fit,choose,MODELS,TRAIN,SCORE,sha
from decoder import evalp,emit,match
P=pl.Path(__file__).resolve().parent;out=P/'trained';out.mkdir(exist_ok=True)
def run(m,mode):
 dest=P/f'{mode}{m:02}.bin';args=[str(P/'rebuild'),str(P/f'month{m:02}.bin'),mode];args+=([str(P/f'target{m:02}.txt')] if mode=='train' else [str(out/(n+'.txt')) for n in MODELS]);t=time.time()
 with open(dest,'wb') as f,open(P/f'{mode}{m:02}.log','w') as log:subprocess.run(args,stdout=f,stderr=log,check=True)
 print(mode,m,'done',round(time.time()-t,2),dest.stat().st_size,flush=True);return dest
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e:train=list(e.map(lambda m:run(m,'train'),range(1,5)))
meta=fit(train,out); (out/'model_metadata.json').write_text(json.dumps(meta,indent=2));print('fit done',flush=True)
for f in train:f.unlink()
# Five complete chronological monthly replays; May calibration only, no holdout tuning.
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e:
 futures={m:e.submit(run,m,'score') for m in range(5,10)};selected={};grades=[]
 for m in range(5,10):
  dest=futures[m].result();a=np.memmap(dest,dtype=SCORE,mode='r');t=a['fill'].copy();target=np.loadtxt(P/f'target{m:02}.txt',dtype='i8',ndmin=2)
  for i,n in enumerate(MODELS):
   p=np.ascontiguousarray(a['p'][:,2*i:2*i+2]);assert np.isfinite(p).all()
   if m==5:
    selected[n]=choose(t,p,target)
    # if grid misses count constraint, derive thresholds using a fine monotonic mode-0 quantile grid; May only.
    if selected[n]['status']!='COUNT_SAFE':
     k=len(target);hi=np.quantile(p.max(1),1-k/len(t));r=evalp(t,p,target,float(hi),float(hi),0)
     if .95*k<=r['proposals']<=1.15*k:selected[n]={'status':'COUNT_SAFE','hi':float(hi),'lo':float(hi),'mode':0,**r,'fallback':'May quantile only'}
    s=selected[n];print('calibration',n,s,flush=True)
   s=selected[n]
   if s['status']=='COUNT_SAFE':
    res=evalp(t,p,target,s['hi'],s['lo'],s['mode']);grades.append(dict(model=n,month=m,ledger=len(target),**res));ix=emit(t,p,s['hi'],s['lo'],s['mode']);pd.DataFrame({'decision_time_msc':a['t'][ix],'fill_time_msc':t[ix],'side':np.where(p[ix,0]>=p[ix,1],1,-1)}).to_csv(out/f'{n}_proposals_{m:02}.csv.gz',index=False,compression='gzip')
   else:grades.append(dict(model=n,month=m,ledger=len(target),status='UNCALIBRATED'))
   print('grade',grades[-1],flush=True)
  if m==5:(out/'selected.json').write_text(json.dumps(selected,indent=2))
  pd.DataFrame(grades).to_csv(out/'grades.csv',index=False);del a;dest.unlink()
print('COMPLETE',flush=True)
