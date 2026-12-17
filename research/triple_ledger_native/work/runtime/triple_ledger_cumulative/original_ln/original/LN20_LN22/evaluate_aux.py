import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd
from sklearn.metrics import roc_auc_score
from pathlib import Path
P=Path(__file__).parent;D=np.dtype([('decision','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('x','<f4',(754,)),('aux','<f4',(8,5))]);a=np.fromfile(P/'train05.bin',D);names=['graph','control_aux','frozen_aux','joint_aux'];rows=[];entry=[]
for name in names:
 m=np.load(P/f'{name}.npz');ix=m['ix'];raw=a['x'][:,ix];x=np.clip((raw-m['mu'])/m['sd'],-8,8);z=np.einsum('bik,ihk->bih',x,m['w'])+m['b'];z=z/(1+abs(z));o=np.einsum('bih,iho->bo',z,m['n'])+m['c'];l,r=m['pairs'].T;G=np.stack([raw[:,l,22]*raw[:,r,22],raw[:,l,28]*raw[:,r,28],1/(1+abs(raw[:,l,27]-raw[:,r,27])),1/(1+abs(raw[:,l,32]-raw[:,r,32])),raw[:,l,30]*raw[:,r,30]],2);g=np.einsum('bej,ej->be',G,m['g'][:,1:])+m['g'][:,0];g=.5+.5*g/(1+abs(g));o+=np.einsum('beh,eho->bo',z[:,l]*z[:,r]*g[:,:,None],m['e']);p=1/(1+np.exp(-o));y=a['y'];w=a['w'];pos=y>0;entry.append(dict(name=name,entry_auc=roc_auc_score(pos,p[:,0],sample_weight=w),direction_auc=roc_auc_score(y[pos]==1,p[pos,1],sample_weight=w[pos])))
 for i,h in enumerate([5,10,15,20,30,45,60,180]):
  aux=a['aux'][:,i];v=(aux[:,0]>0)&(abs(aux[:,1])==1);t=aux[v,1]>0;pr=z[v,i,0]-z[v,i,1]; auc=roc_auc_score(t,pr,sample_weight=w[v]);v2=aux[:,0]>0;mae=np.average(abs(z[v2,i,2]-aux[v2,2]),weights=w[v2]);rows.append(dict(name=name,horizon=h,first_touch_direction_auc=auc,terminal_mae=mae,valid=int(v.sum())))
 if name!='graph':
  sample=np.arange(0,len(a),13)[:2048];out=np.stack([p[:,0]*p[:,1],p[:,0]*(1-p[:,1])],1);np.savez_compressed(P/f'{name}_may_fixture.npz',x=a['x'][sample],p=out[sample])
pd.DataFrame(rows).to_csv(P/'aux_prediction.csv',index=False);pd.DataFrame(entry).to_csv(P/'sample_entry_auc.csv',index=False);print(pd.DataFrame(entry).to_string(index=False));print(pd.DataFrame(rows).pivot(index='horizon',columns='name',values='first_touch_direction_auc').round(4).to_string())
