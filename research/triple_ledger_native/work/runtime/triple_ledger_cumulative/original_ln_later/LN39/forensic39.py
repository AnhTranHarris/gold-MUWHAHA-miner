import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='4'
import numpy as np,pandas as pd
from pathlib import Path
from sklearn.metrics import roc_auc_score
P=Path(__file__).resolve().parent;W=Path('/tmp/ln39');R=P/'results';DAY=86400000
# Shared feature definitions. Side is hypothetical (known at decision), not best future side.
def structures(p,h,side,spread):
 s=np.asarray(side);r8=s*p[:,30];p8=-s*p[:,31];pos8=-s*(p[:,32]+1/(1+200*p[:,33])) # remove prior offset: range units dollars
 # LN38 range-position regularization offset: x=(mid-lo)*2/(1+range2)-1, center correction +1/(1+range2)
 rec=s*(p[:,0]+.5*p[:,10])/(.15+p[:,13]);tr=s*h[:,16];tr15=s*h[:,24];loc=s*h[:,17];mean=s*h[:,18]
 qrate=h[:,3]/(.5+h[:,19]);impact=h[:,4]/(.01+h[:,20]);spread_rel=spread/(.01+h[:,21]);cost=spread/(.1+p[:,33]);
 return dict(pull=p8,price_discount=pos8,reclaim=rec,trend5=tr,trend15=tr15,location5=loc,mean5=mean,activity_ratio=qrate,impact_ratio=impact,relative_spread=spread_rel,spread_range=cost,pull_reclaim=p8*np.maximum(rec,0),trend_pull=tr*p8,trend_reclaim=tr*rec,activity_reclaim=np.log1p(qrate)*rec,discount_reclaim=pos8*np.maximum(rec,0),trend_consistency=tr*tr15)
def load(m):
 f=pd.read_csv(f'/tmp/ln38/forensic{m:02}.csv');p=np.fromfile(f'/tmp/ln38/fx{m:02}.bin','f4').reshape(-1,60);h=np.fromfile(W/f'fx{m:02}.bin','f4').reshape(-1,40);y=np.fromfile(f'/tmp/ln38/fy{m:02}.bin','f4').reshape(-1,2,8)/100.;assert len(f)==len(p)==len(h)==len(y);s=f.side.to_numpy();v=y[np.arange(len(f)),(s<0).astype('i4')];opp=y[np.arange(len(f)),(s>0).astype('i4')];f['r']=.6*v[:,3]+.4*v[:,5];f['delta']=.5*(f.r-(.6*opp[:,3]+.4*opp[:,5]));f['mark30']=v[:,3];f['block']=f.t//DAY%5;f['valid']=np.isfinite(v).all(1)&(f.fill-f.t<=2000)&(f.t%DAY>=120000)&(f.fill%DAY<DAY-32000);return f,p,h
if __name__=='__main__':
 frames=[]
 for m in range(1,10):
  f,p,h=load(m);z=structures(p,h,f.side.to_numpy(),f.spread.to_numpy());frames.append(pd.concat([f,pd.DataFrame(z)],axis=1));print('forensic',m,len(f),flush=True)
 d=pd.concat(frames,ignore_index=True);d=d[d.valid];cols=list(z);rows=[];groups=[]
 for src in ['ledger','36','37','random']:
  for bl in ['fit','cal','diag']:
   a=d[(d.source==src)&((d.block>=2) if bl=='fit' else d.block==(0 if bl=='cal' else 1))];v=a.r>0
   for k in cols:
    x=a[k].to_numpy();rows.append(dict(source=src,block=bl,feature=k,n=len(a),auc=roc_auc_score(v,x),mean_win=x[v].mean(),mean_fail=x[~v].mean(),corr=np.corrcoef(x,np.clip(a.delta,-5,5))[0,1]))
   # fixed interpretable bins, no outcome-tuned binning
   b=a.assign(pull=np.where(a.pull>.05,1,0),reclaim=np.where(a.reclaim>0,1,0),trend=np.where(a.trend5>.1,1,np.where(a.trend5<-.1,-1,0)),activity=np.where(a.activity_ratio>1.1,1,0),cheap=np.where(a.relative_spread<1,1,0))
   g=b.groupby(['pull','reclaim','trend','activity','cheap']).agg(n=('r','size'),reward=('r','mean'),mark30=('mark30','mean'),contrast=('delta','mean')).reset_index();g['source']=src;g['block']=bl;groups.append(g)
 pd.DataFrame(rows).to_csv(R/'forensic_features.csv',index=False);pd.concat(groups).to_csv(R/'forensic_joint.csv',index=False)
 print(pd.DataFrame(rows).query("block=='diag'").sort_values('corr',ascending=False).groupby('source').head(6).to_string(index=False),flush=True)
 a=pd.concat(groups);b=a.groupby(['source','block','pull','reclaim','trend']).apply(lambda x:pd.Series({'n':x.n.sum(),'r':np.average(x.reward,weights=x.n),'delta':np.average(x.contrast,weights=x.n)}),include_groups=False).reset_index();b.to_csv(R/'joint_summary.csv',index=False);print(b[(b.source=='36')&(b.block.isin(['cal','diag']))].to_string(index=False),flush=True)
