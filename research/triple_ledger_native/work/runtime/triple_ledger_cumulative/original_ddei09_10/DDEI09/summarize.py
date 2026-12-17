from pathlib import Path
import pandas as pd
D=Path(__file__).resolve().parent
for f in ['score','qa','forecast','atlas']:
 a=pd.concat([pd.read_csv(x) for x in sorted(D.glob(f+'_[2-9].csv'))]);a.to_csv(D/(f+'_all.csv'),index=False)
 if f=='score':s=a.groupby(['config','kind','policy','lat']).sum(numeric_only=True).drop(columns='month')
 elif f=='forecast':
  s=a.groupby(['config','kind','model']).sum(numeric_only=True);s['reserve_mae']=s.reserve_abs/(6*s.n);s['regret_mae']=s.regret_abs/(6*s.regret_n)
 elif f=='atlas':s=a.groupby(['kind','rel','role','age']).sum(numeric_only=True)
 else:continue
 s.to_csv(D/(f+'_summary.csv'))
