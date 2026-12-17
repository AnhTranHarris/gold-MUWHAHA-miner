import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from forensic import *
rows=[]
for m in range(1,10):
 f=pd.read_csv(W/f'forensic{m:02}.csv');x=np.fromfile(W/f'fx{m:02}.bin','f4').reshape(-1,60);y=np.fromfile(W/f'fy{m:02}.bin','f4').reshape(-1,2,8)/100.;r=.6*y[:,:,3]+.4*y[:,:,5];d=(r[:,0]-r[:,1])/2;c=r.mean(1);trend=np.sign(x[:,30]);trend[trend==0]=1;v=x[:,30]/(.05+x[:,34]);fast=x[:,0]/(.05+x[:,4]);cross=trend*fast;strength=abs(v);phase=np.where(cross<-.15,0,np.where(cross>.15,2,1));risk=f.spread.to_numpy()/(.1+x[:,34]);session=(f.t.to_numpy()%DAY)//28800000;vol=np.digitize(x[:,34],[.5,1.2,2.5]);reg=np.digitize(risk,[.12,.3,.6]);good=np.isfinite(d)&(f.fill-f.t<=2000)&(f.t%DAY>=120000)&(f.fill%DAY<DAY-32000);b=f.t//DAY%5
 for src in ['ledger','random','36','37']:
  ok=good&(f.source==src);a=pd.DataFrame(dict(month=m,source=src,block=np.where(b>=2,'fit',np.where(b==0,'cal','diag')),phase=phase,vol=vol,risk=reg,session=session,strong=(strength>.45).astype('i1'),n=1,continuation=trend*d,reversal=-trend*d,common=c,actual=r[np.arange(len(r)),(f.side<0).to_numpy('i4')],is_reversal=(f.side*trend<0).astype('i1')))[ok];rows.append(a.groupby(['month','source','block','phase','vol','risk','session','strong']).sum(numeric_only=True).reset_index())
a=pd.concat(rows);a.to_csv(R/'conditional_forensic.csv',index=False)
for src in ['ledger','random','36']:
 z=a[a.source==src].groupby(['block','phase','vol']).sum(numeric_only=True);z['continuation_mean']=z.continuation/z.n;z['reversal_mean']=z.reversal/z.n;z['actual_mean']=z.actual/z.n;z['common_mean']=z.common/z.n;z['reversal_share']=z.is_reversal/z.n;print(src,z[['n','continuation_mean','common_mean','actual_mean','reversal_share']].round(4).to_string())
