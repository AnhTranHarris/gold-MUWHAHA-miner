from pathlib import Path
import pandas as pd
D=Path(__file__).resolve().parent
for folder,keys,months in [(D,['kind','config','policy','lat'],range(2,10)),(D.parent/'DDEI08',['config','lat'],range(1,10))]:
 s=pd.concat([pd.read_csv(folder/f'score_{m}.csv') for m in months]);s.groupby(keys).sum(numeric_only=True).drop(columns='month').reset_index().to_csv(folder/'score_summary.csv',index=False)
a=pd.concat([pd.read_csv(D/f'atlas_{m}.csv') for m in range(2,10)]).groupby(['kind','relation','role','phase']).sum(numeric_only=True).drop(columns='month').reset_index();a['mean_delta_usd']=a.delta/a.n/100;a['improvement_rate']=a.better/a.n;a.to_csv(D/'atlas_summary.csv',index=False)
