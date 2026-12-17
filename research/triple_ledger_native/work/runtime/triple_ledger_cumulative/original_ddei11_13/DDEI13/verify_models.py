import importlib.util,pathlib,json
import numpy as np,pandas as pd,lightgbm as lgb
D=pathlib.Path(__file__).resolve().parent;sp=importlib.util.spec_from_file_location('ddei13_run',D/'run.py');R=importlib.util.module_from_spec(sp);sp.loader.exec_module(R);out=[]
for m in range(2,10):
 with np.load(R.A.W/f'fit_{m-1}.npz') as f:z={k:f[k] for k in f.files}
 days=np.unique(z['time']//86400000);cut=int(days[max(1,int(len(days)*.65))])*86400000;c=R.rows(z,z['time']>=cut);v=json.loads((D/f'models_{m}.json').read_text());records=pd.read_csv(D/f'cal_{m}.csv');assert len(v['models'])==6
 for (fam,s),g in records.groupby(['model','side']):
  key=f'{fam}_{s}';mod=lgb.Booster(model_str=v['models'][key]);ix=np.flatnonzero(c['side']==s);p=R.temperature(mod.predict(R.features(c,fam,ix),num_threads=2),v['temps'][key]);y=c['y'][ix];nll=-np.log(np.clip(p[np.arange(len(ix)),y],R.EPS,1)).mean();assert abs(nll-g.nll_cal.iloc[0])<1e-10;out.append(dict(month=m,model=fam,side=s,cal_n=len(ix),nll=nll,abs_error=abs(nll-g.nll_cal.iloc[0])))
pd.DataFrame(out).to_csv(D/'model_readback_qa.csv',index=False);print('model readbacks',len(out))
