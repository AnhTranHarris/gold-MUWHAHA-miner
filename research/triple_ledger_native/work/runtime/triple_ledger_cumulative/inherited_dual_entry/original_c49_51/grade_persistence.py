
from pathlib import Path
import numpy as np,pandas as pd,hashlib,re,zipfile,io
P=Path(__file__).resolve().parent;R=P.parent;old=R/'hg_loss_focus46';W=Path('/tmp/hg49')
Z=zipfile.ZipFile(next(R.glob('*Daily_Reset_Survivability*.zip')))
risk=pd.read_csv(io.BytesIO(Z.read('daily_risk.csv')))
source=zipfile.ZipFile(next(R.glob('*Corrected_CHECKPOINT*.zip')))
import json
pins=json.loads(source.read('clean_v4/quote_pins.json'))
log=(W/'stream.log').read_text()
rows=[];context=[];qa=[]
for m in range(1,10):
 t=np.fromfile(W/f'in{m:02}.bin','i8').reshape(-1,8)
 raw=np.fromfile(W/f'out{m:02}.bin','i4').reshape(-1,49)
 z=np.load(old/'derived_paths'/f'm{m:02}.npz');path=z['paths'];F=z['fill'];np.testing.assert_array_equal(t[:,0],F)
 assert len(t)==len(raw) and np.all(raw[:,-1]==1)
 mt=re.search(rf'MONTH {m} QUOTES (\d+) FILLS (\d+) SHA ([0-9a-f]+)',log)
 assert mt and int(mt[1])==pins[m-1]['quotes'] and int(mt[2])==len(t) and mt[3]==pins[m-1]['sha256']
 a=raw[:,:48].reshape(-1,3,2,8);j=np.arange(len(t));s=t[:,2];cash=t[:,5]
 # no confirmed positive can lack earlier positive in original witness
 for h in range(3):
  ok=path[:,h,0]>0
  for k in range(3):
   has=a[:,h,:,2+k]>=0;assert np.all((a[:,h,:,5+k]>0)==has)
   assert np.all(a[:,h,:,5+k][ok]<=np.maximum(path[:,h,1:3][ok],0))
   assert np.all(~has[ok] | (path[:,h,5:7][ok]>=0))
  for c,mask in [('loss',cash<0),('win',cash>0),('flat',cash==0)]:
   good=ok&mask
   for d,k in enumerate([250,500,1000]):
    sel=a[j,h,s,5+d];opp=a[j,h,1-s,5+d];ts=a[j,h,s,2+d];to=a[j,h,1-s,2+d]
    r=dict(month=m,horizon=['15s','30s','lifetime'][h],cohort=c,confirmation_ms=k,n=int(mask.sum()),covered=int(good.sum()),selected_positive=int((good&(path[j,h,1+s]>0)).sum()),selected_confirmed=int((good&(sel>0)).sum()),opposite_confirmed=int((good&(opp>0)).sum()),selected_only=int((good&(sel>0)&(opp<=0)).sum()),opposite_only=int((good&(sel<=0)&(opp>0)).sum()),both=int((good&(sel>0)&(opp>0)).sum()),neither=int((good&(sel<=0)&(opp<=0)).sum()),selected_by_5s=int((good&(ts>=0)&(ts<=5000)).sum()),opp_earlier=int((good&(to>=0)&((ts<0)|(to<ts))).sum()),selected_floor_cents=int(sel[good].sum()),opposite_floor_cents=int(opp[good].sum()),gross_loss_cents=int(-np.minimum(cash[good&(sel>0)],0).sum()))
    rows.append(r)
 for date in risk[risk.month==m].date:
  rec=np.load(io.BytesIO(Z.read(f'evidence/m{m:02}_100_500_0/{date}/Clean_V5.npz')));o=rec['o'];mask=o[:,14]>0;o=o[mask];f=rec['f'][mask];sd=rec['s'][mask];ix=np.searchsorted(F,f);np.testing.assert_array_equal(F[ix],f);n=len(f);ii=np.arange(n);c=o[:,5];order=np.lexsort((ii,o[:,1]));cum=np.r_[0,np.cumsum(c[order])];dep=np.maximum.accumulate(cum)-cum;prior=np.searchsorted(o[order,1],o[:,12],side='left');streak=np.zeros(n+1,'i4')
  for i in range(1,n+1):streak[i]=streak[i-1]+1 if c[order[i-1]]<0 else 0
  for tag,ct in [('underwater',dep[prior]>0),('prior2plus',streak[prior]>=2),('at_high',dep[prior]==0)]:
   for co,coh in [('loss',c<0),('win',c>0)]:
    good=ct&coh&(path[ix,2,0]>0);sel=a[ix,2,sd,6];opp=a[ix,2,1-sd,6];ts=a[ix,2,sd,3]
    context.append(dict(month=m,context=tag,cohort=co,covered=int(good.sum()),selected_confirmed=int((good&(sel>0)).sum()),opposite_only=int((good&(sel<=0)&(opp>0)).sum()),confirmed_by_5s=int((good&(ts>=0)&(ts<=5000)).sum()),confirmed_loss_cents=int(-np.minimum(c[good&(sel>0)],0).sum())))
 qa.append(dict(month=m,quotes=int(mt[1]),fills=len(t),sha=mt[3],actual_cash_verified=int(raw[:,-1].sum())))
 # compact derived evidence, not raw data. Atomic write per month.
 dest=P/'derived_persistence';dest.mkdir(exist_ok=True)
 np.savez_compressed(dest/f'm{m:02}.tmp.npz',fill=F,persistence=a)
 (dest/f'm{m:02}.tmp.npz').replace(dest/f'm{m:02}.npz')
pd.DataFrame(rows).to_csv(P/'persistence_grades.csv',index=False)
pd.DataFrame(context).groupby(['month','context','cohort'],as_index=False).sum(numeric_only=True).to_csv(P/'persistence_context.csv',index=False)
pd.DataFrame(qa).to_csv(P/'stream_qa.csv',index=False)
