"""Widened cycle: prior forward-month residual correction by source-motivated lifecycle cohort.
Calibrator only sees completed previous-month observations. Preserve nested risks after corrections.
"""
from fit import *
def cohort(x):return (x[:,16].astype('i4')*8+np.digitize(x[:,0],[3,7,14])*2+x[:,17].astype('i4'))
def main(m):
 out=T/f'calibrated{m:02}.npz'
 if out.exists():return
 a=np.load(E/f'target{m:02}.npz');b=np.load(E/f'target{m-1:02}.npz');p=np.load(T/f'pred{m:02}.npz')['pred'][:,3];pp=np.load(T/f'pred{m-1:02}.npz')['pred'][:,3];z=np.load(T/f'label{m:02}.npz');zz=np.load(T/f'label{m-1:02}.npz');k=cohort(a['x']);kk=cohort(b['x']);cal=p.copy();tables=[];rows=[]
 # Shrink conditional residuals toward global forward residual (event weighting, matching validation population).
 for c in range(15):
  va=zz['valid'][:,c//5];y=zz['y'][va,c];v=pp[va,c];r=y-v;bin0=np.minimum((v*10).astype('i4'),9);bin1=np.minimum((p[:,c]*10).astype('i4'),9);key=kk[va]*10+bin0;te=k*10+bin1
  n=np.bincount(key,minlength=160);r0=np.bincount(key,weights=r,minlength=160);glob=r.mean();parent=np.bincount(kk[va],weights=r,minlength=16);pc=np.bincount(kk[va],minlength=16);parent=(parent+1000*glob)/(pc+1000);resid=(r0+500*parent[np.arange(160)//10])/(n+500);cal[:,c]=np.clip(p[:,c]+resid[te],0,1);tables.append(resid)
 # Conservative projection to nested horizons and barriers; recovery monotonically cumulative.
 v=cal.reshape(-1,3,5);v[:,:,:4]=np.minimum.accumulate(v[:,:,:4],axis=2);v[:]=np.maximum.accumulate(v,axis=1);assert (np.diff(v[:,:,:4],axis=2)<=1e-6).all() and (np.diff(v,axis=1)>=-1e-6).all()
 for h in range(3):
  va=z['valid'][:,h];y=z['y'][va,h*5:h*5+5];
  for typ,q in [('raw',p),('calibrated',cal)]:
   f=q[va,h*5:h*5+5]
   for c in range(5):rows.append(dict(month=m,design=typ,horizon=[3,7,30][h],event=['additional_025','additional_050','additional_100','additional_200','recovery'][c],n=len(y),observed=y[:,c].mean(),predicted=f[:,c].mean(),brier=np.mean((f[:,c]-y[:,c])**2)))
 np.save(D/f'calibrator_{m:02}.npy',np.array(tables));np.savez(out,pred=cal);pd.DataFrame(rows).to_csv(D/f'recal_{m:02}.csv',index=False);print('CALIBRATED',m,len(cal),flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[1:]):main(m)
