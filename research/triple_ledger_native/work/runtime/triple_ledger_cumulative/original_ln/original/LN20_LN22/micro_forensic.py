import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd
from pathlib import Path
from sklearn.metrics import roc_auc_score
P=Path(__file__).parent
D=np.dtype([('decision','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('x','<f4',(754,)),('micro','<f4',(72,)),('target','<f4',(5,)),('pad','V4')]);A=np.dtype([('decision','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('x','<f4',(754,)),('aux','<f4',(8,5))]);a=np.fromfile(P/'micro05.bin',D);b=np.fromfile(P/'train05.bin',A);assert len(a)==len(b)==32879
for k in ['decision','fill','y','w','x']:assert np.array_equal(a[k],b[k]),k
names=['spread','elapsed_gap','group_rows','net_mid_eff','abs_mid','bid_pressure','ask_pressure','spread_pressure','changed_quotes','intragroup_mid','intragroup_spread','abs_bid_ask'];names+= [f'{h}ms_{f}' for h in [250,1000,3000,5000,10000,20000] for f in ['activity','bid_pressure','ask_pressure','spread_pressure','bid_travel','ask_travel','spread_travel','mid_travel','change_fraction','mid_eff']];phase=(a['decision']//1000)%60;pos=a['y']>0;w=a['w'];rows=[]
for i,name in enumerate(names):
 x=a['micro'][:,i];z=[];weights=[]
 for l,h in [(0,5),(5,10),(10,20),(20,30),(30,45),(45,60)]:
  k=(phase>=l)&(phase<h);z.append(roc_auc_score(pos[k],x[k],sample_weight=w[k]));weights.append(w[k&pos].sum())
 auc=np.average(z,weights=weights);rows.append(dict(name=name,within_phase_auc=auc,discrimination=max(auc,1-auc)))
pd.DataFrame(rows).sort_values('discrimination',ascending=False).to_csv(P/'micro_forensic.csv',index=False);print(pd.DataFrame(rows).sort_values('discrimination',ascending=False).head(8).to_string(index=False));print('identical original features and sample IDs',len(a))
