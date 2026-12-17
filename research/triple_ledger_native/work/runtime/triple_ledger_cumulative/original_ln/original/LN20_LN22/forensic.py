import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd
from sklearn.metrics import roc_auc_score
from pathlib import Path
P=Path(__file__).parent
D=np.dtype([('decision','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('x','<f4',(754,)),('aux','<f4',(8,5))]);a=np.fromfile(P/'train05.bin',D);assert len(a)==32879
m=np.load(P/'graph.npz');ix=m['ix'];raw=a['x'][:,ix];x=np.clip((raw-m['mu'])/m['sd'],-8,8);z=np.einsum('bik,ihk->bih',x,m['w'])+m['b'];z=z/(1+abs(z));o=np.einsum('bih,iho->bo',z,m['n'])+m['c'];l,r=m['pairs'].T;G=np.stack([raw[:,l,22]*raw[:,r,22],raw[:,l,28]*raw[:,r,28],1/(1+abs(raw[:,l,27]-raw[:,r,27])),1/(1+abs(raw[:,l,32]-raw[:,r,32])),raw[:,l,30]*raw[:,r,30]],2);g=np.einsum('bej,ej->be',G,m['g'][:,1:])+m['g'][:,0];g=.5+.5*g/(1+abs(g));o+=np.einsum('beh,eho->bo',z[:,l]*z[:,r]*g[:,:,None],m['e']);p=1/(1+np.exp(-o));score=p[:,0]*np.maximum(p[:,1],1-p[:,1]);y=a['y'];positive=y>0;w=a['w'];phase=(a['fill']//1000)%60;horizons=[5,10,15,20,30,45,60,180];rows=[];miss=positive&(score<.0820848563);false=~positive&(score>=.0820848563);hit=positive&(score>=.0820848563)
for h,seconds in enumerate(horizons):
 q=a['aux'][:,h];v=q[:,0]>0;event=(abs(q[:,1])==1);alignment=np.where(y==1,1,-1)*q[:,1];
 for name,mask in [('ledger_window',positive),('nonwindow',~positive),('missed_score',miss),('offwindow_high_score',false),('qualified_window',hit)]:
  k=mask&v;weights=w[k];avg=lambda z:np.average(z[k],weights=weights) if k.any() else np.nan
  rows.append(dict(horizon=seconds,cohort=name,sampled=int(k.sum()),weighted_n=int(weights.sum()),first_touch=avg(event),correct_first_touch=avg(alignment==1) if name in ('ledger_window','missed_score','qualified_window') else np.nan,mean_abs_terminal=avg(abs(q[:,2])),mean_abs_excursion_asymmetry=avg(abs(q[:,3])),mean_total_excursion=avg(q[:,4])))
pd.DataFrame(rows).to_csv(P/'forensic_aux.csv',index=False)
rows=[]
for lo,hi in [(0,5),(5,10),(10,20),(20,30),(30,45),(45,60)]:
 k=(phase>=lo)&(phase<hi);rows.append(dict(phase=f'{lo}-{hi}',samples=int(k.sum()),entry_window_auc=roc_auc_score(positive[k],score[k],sample_weight=w[k]),positive_weight=int(w[k&positive].sum()),negative_weight=int(w[k&~positive].sum()),qualified_positive_weight=int(w[k&hit].sum()),qualified_negative_weight=int(w[k&false].sum())))
pd.DataFrame(rows).to_csv(P/'forensic_phase.csv',index=False)
print('sample',len(a),'positive',positive.sum(),'below_score',miss.sum(),'off_window_high',false.sum());print(pd.read_csv(P/'forensic_phase.csv').to_string(index=False));d=pd.read_csv(P/'forensic_aux.csv');print(d[d.cohort.isin(['missed_score','offwindow_high_score'])].to_string(index=False))
