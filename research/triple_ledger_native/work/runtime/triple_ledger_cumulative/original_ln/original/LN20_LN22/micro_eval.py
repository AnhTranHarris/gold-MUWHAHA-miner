import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd
from pathlib import Path
from sklearn.metrics import roc_auc_score
from fit_micro import D,graph_logits
P=Path(__file__).parent;a=np.fromfile(P/'micro05.bin',D);g=graph_logits(a['x']);raw=np.c_[a['micro'],g].astype('f4');y=a['y'];w=a['w'];pos=y>0;rows=[];aux=[];p=1/(1+np.exp(-g));rows.append(dict(name='control_aux',entry_auc=roc_auc_score(pos,p[:,0],sample_weight=w),direction_auc=roc_auc_score(y[pos]==1,p[pos,1],sample_weight=w[pos])));sample=np.arange(0,len(a),13)[:2048]
for name in ['micro_control','micro_supervised']:
 m=np.load(P/f'{name}.npz');x=np.clip((raw-m['mu'])/m['sd'],-8,8);z=x@m['w'].T+m['b'];z=z/(1+abs(z));o=g+m['c']+z@m['n'].T+(z@m['couple'].T)*np.tanh(g);p=1/(1+np.exp(-o));rows.append(dict(name=name,entry_auc=roc_auc_score(pos,p[:,0],sample_weight=w),direction_auc=roc_auc_score(y[pos]==1,p[pos,1],sample_weight=w[pos])))
 a0=a['target'];v=a0[:,0]>0
 for j,n in enumerate(['mid_change','spread_change','log_arrival_gap','abs_mid_change']):
  t=a0[v,j+1];pred=z[v,j];wt=w[v];mae=np.average(abs(t-pred),weights=wt);mean=np.average(t,weights=wt);auc=np.nan
  if j<2:
   k=t!=0;auc=roc_auc_score(t[k]>0,pred[k],sample_weight=wt[k])
  aux.append(dict(name=name,objective=n,mae=mae,constant_mean_mae=np.average(abs(t-mean),weights=wt),nonzero_sign_auc=auc))
 np.savez_compressed(P/f'{name}_fixture.npz',x=a['x'][sample],micro=a['micro'][sample],p=np.stack([p[:,0]*p[:,1],p[:,0]*(1-p[:,1])],1)[sample])
pd.DataFrame(rows).to_csv(P/'micro_entry_auc.csv',index=False);pd.DataFrame(aux).to_csv(P/'micro_aux_prediction.csv',index=False);print(pd.DataFrame(rows).to_string(index=False));print(pd.DataFrame(aux).to_string(index=False))
