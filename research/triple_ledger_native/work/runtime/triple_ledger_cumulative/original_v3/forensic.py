import sys
from pathlib import Path
import numpy as np,pandas as pd
P,O,W=map(Path,sys.argv[1:]); Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]); D=np.dtype([('id','<i8'),('t','<i8'),('decision_t','<i8'),('f','<i4'),('kind','<i4'),('complete','<i4'),('gap','<i4'),('y','<f4',(2,12)),('x','<f4',(228,))]); rows=[];effects=[];trans=[];refs=[]
for m in range(1,10):
 d=pd.read_csv(P/f'AOVL30_reference_{m:02}.csv.gz');r=np.memmap(W/'work'/f'rows{m:02}.bin',D,'r');q=np.memmap(W/'raw'/f'month{m:02}.bin',Q,'r');rr=r[r['kind']==0];assert np.array_equal(rr['id'],d.original_row) and np.array_equal(rr['f'],d.f);f=d.f.to_numpy();p=f-1;db=q['b'][f]-q['b'][p];da=q['a'][f]-q['a'][p];d['fill_mid_change']=(db+da)/2;d['fill_spread_change']=da-db;d['pre_spread']=q['a'][p]-q['b'][p];d['fill_spread']=q['a'][f]-q['b'][f];
 for field in ['peak_age_ms','pre_peak_min_cents','first_positive_age_ms','positive_ms']:d[field]=np.where(d.side=='BUY',d['buy_'+field],d['sell_'+field]);
 d['capture']=np.where(d.same_peak>0,d.net/d.same_peak,np.nan);d['band']=pd.to_datetime(d.decision_t,unit='ms').dt.hour//4;refs.append(d)
 for k in range(3):
  z=r[(r['kind']==k)&(r['complete']==1)&(r['gap']<=2000)];y=z['y'][:,:,0];bx=(y[:,0]>0)&(y[:,1]<=0);sx=(y[:,1]>0)&(y[:,0]<=0);x=z['x'];b=x[bx];s=x[sx];delta=(b.mean(0)-s.mean(0))/(np.sqrt((b.var(0)+s.var(0))/2)+1e-6);effects.extend([(m,k,j,len(b),len(s),float(v)) for j,v in enumerate(delta)]);ff=z['f'];bb=q['b'][ff]-q['b'][ff-1];aa=q['a'][ff]-q['a'][ff-1];
  for name,sig in [('decision_mid_500ms',x[:,0]+x[:,1]),('fill_mid_UNAVAILABLE',bb+aa),('fill_bid_UNAVAILABLE',bb),('fill_ask_UNAVAILABLE',aa),('fill_spread_UNAVAILABLE',aa-bb)]:
   for side,mask in [('BUY',bx),('SELL',sx)]:
    v=sig[mask];trans.append([m,k,name,side,len(v),float(v.mean()),float(np.median(v)),int((v>0).sum()),int((v<0).sum())]);
 print('forensic',m,flush=True)
d=pd.concat(refs,ignore_index=True)
for m,a0 in [('ALL',d),*list(d.groupby('month'))]:
 for side,a in a0.groupby('side'):
  for label,g in [('all',a),('within30',a[a.hold<=30000]),('exclusive_correct',a[a.cls==side+'_ONLY']),('exclusive_wrong',a[a.cls==('SELL' if side=='BUY' else 'BUY')+'_ONLY']),('both',a[a.cls=='BOTH_PROFIT']),('high_capture',a[(a.hold<=30000)&(a.net>=100)&(a.capture>=.8)]),*[(f'clock_{b}',g) for b,g in a.groupby('band')]]:
   if len(g):rows.append(dict(month=m,side=side,cohort=label,n=len(g),net_cents=g.net.sum(),wins=(g.net>0).sum(),median_hold_ms=g.hold.median(),median_peak_cents=g.same_peak.median(),median_first_positive_ms=g.first_positive_age_ms[g.first_positive_age_ms>=0].median(),median_peak_age_ms=g.peak_age_ms.median(),median_adverse_cents=g.pre_peak_min_cents.median(),median_dwell_ms=g.positive_ms.median(),median_capture=g.capture.median(),median_pre_spread=g.pre_spread.median(),median_fill_spread=g.fill_spread.median(),mean_fill_mid_change=g.fill_mid_change.mean(),mean_fill_spread_change=g.fill_spread_change.mean(),direction_regret=g.direction_regret.sum()))
a=pd.DataFrame(rows);a.to_csv(O/'side_forensics.csv',index=False);pd.DataFrame(effects,columns=['month','kind','feature','buy_n','sell_n','standardized_buy_minus_sell']).to_csv(O/'feature_contrasts.csv',index=False);pd.DataFrame(trans,columns=['month','kind','signal','side','n','mean','median','positive','negative']).to_csv(O/'transition_audit.csv',index=False);print(a[(a.month=='ALL')&a.cohort.isin(['all','within30','exclusive_correct','exclusive_wrong','high_capture'])].to_string(index=False))
