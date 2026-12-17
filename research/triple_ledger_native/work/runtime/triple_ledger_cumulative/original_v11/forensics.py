"""Full new-candidate diagnostic, not a live rule calibration. All 1.503M event rows retained."""
from pathlib import Path
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl11');P=Path('/tmp/aovl7');E=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('reason','<i4'),('native','<i4'),('y','<i4',(2,))],align=True)
rows=[];contexts=[]
for m in range(1,10):
 a=np.fromfile(T/f'e{m}.events',E);x=np.memmap(T/f'e{m}.features','f4','r').reshape(-1,60);move=x[:,53]+x[:,54];g=a['valid']>0;y=a['y'];vol=x[:,50];bands=np.searchsorted(np.quantile(vol,[.25,.5,.75]),vol,side='right');hour=(a['dt']//3600000)%24
 # Diagnostic comparison: follow last movement, oppose it, alternating ordinal (control).
 for k in (1,2,3):
  mask=a['reason']==k;ix=np.flatnonzero(mask);v=g[ix];Y=y[ix][v];both=int((np.sum(Y>0,axis=1)==2).sum());ex=int((np.sum(Y>0,axis=1)==1).sum())
  for name,side in [('follow', (move[ix]<0).astype('i1')),('oppose',(move[ix]>0).astype('i1')),('ordinal_control',(a['f'][ix]&1).astype('i1'))]:
   z=y[ix,side];rows.append(dict(month=m,reason=k,mechanism=name,candidates=len(ix),strict=int(v.sum()),wins=int((v&(z>0)).sum()),net_cents=int(z[v].sum(dtype='i8')),both=both,exclusive=ex,exclusive_correct=int((v&(np.sum(y[ix]>0,axis=1)==1)&(z>0)).sum())))
  for h in range(4):
   for b in range(4):
    j=np.flatnonzero(mask&(hour//6==h)&(bands==b));ok=g[j];Y=y[j][ok];contexts.append(dict(month=m,reason=k,source_clock_6h=h,monthly_volatility_quartile=b,candidates=len(j),strict=int(ok.sum()),buy_wins=int((Y[:,0]>0).sum()),sell_wins=int((Y[:,1]>0).sum()),either_wins=int((Y.max(1)>0).sum()),exclusive=int((np.sum(Y>0,axis=1)==1).sum()),buy_net=int(Y[:,0].sum(dtype='i8')),sell_net=int(Y[:,1].sum(dtype='i8'))))
pd.DataFrame(rows).to_csv(O/'event_direction_forensics.csv',index=False);pd.DataFrame(contexts).to_csv(O/'event_context_forensics.csv',index=False)
a=pd.DataFrame(rows).groupby(['reason','mechanism']).sum(numeric_only=True);a['accuracy']=a.wins/a.candidates;a['exclusive_accuracy']=a.exclusive_correct/a.exclusive;a.to_csv(O/'event_direction_summary.csv');print(a[['candidates','strict','wins','accuracy','exclusive_accuracy','net_cents']].to_string())
