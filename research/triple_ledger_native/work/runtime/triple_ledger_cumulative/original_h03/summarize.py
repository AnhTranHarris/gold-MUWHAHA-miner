from pathlib import Path
import pandas as pd
D=Path(__file__).resolve().parent
for pattern,stem,keys in [('month_[1-9].csv','', ['config','policy','side']),('refine_month_[1-9].csv','refine_', ['config','policy','side']),('probability_[1-9].csv','probability_', ['head']),('ceiling_[1-9].csv','ceiling_', ['source','side']),('forensic_[1-9].csv','forensic_', ['source','side','age','state'])]:
 files=sorted(D.glob(pattern));assert len(files)==9,(pattern,len(files));x=pd.concat([pd.read_csv(f) for f in files],ignore_index=True);x.to_csv(D/(stem+'monthly.csv'),index=False);y=x.drop(columns=['month']+(['side','state'] if stem=='probability_' else [])).groupby(keys,as_index=False).sum(numeric_only=True)
 if stem in ('','refine_'):y['accuracy']=y.wins/y.n*100;y['net_usd']=y.net_cents/100
 y.to_csv(D/(stem+'all.csv'),index=False)
