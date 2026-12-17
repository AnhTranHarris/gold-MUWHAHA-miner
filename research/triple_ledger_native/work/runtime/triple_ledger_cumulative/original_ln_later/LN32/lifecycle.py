"""Offline lifecycle atlas: immutable ledger path metrics, matched/unmatched replay paths.
Only aggregated diagnostics retained. Not training/inference inputs.
"""
from fit import *
import zipfile,numba as nb
@nb.njit(cache=True)
def fast_path(qt,b,a,idx,d):
 out=np.full((len(idx),3,4),np.nan,np.float32)
 for i in range(len(idx)):
  k=idx[i];t=qt[k];e=a[k] if d[i]>0 else b[k];mfe=-1e9;mae=1e9;first=0;n=k
  for h in range(3):
   horizon=(3000,8000,20000)[h];due=t+horizon
   while n<len(qt):
    v=b[n]-e if d[i]>0 else e-a[n];mfe=max(mfe,v);mae=min(mae,v)
    if first==0 and v>=100:first=1
    elif first==0 and v<=-100:first=-1
    if qt[n]>=due:break
    n+=1
   if n>=len(qt) or qt[n]-due>2000:continue
   out[i,h,0]=v;out[i,h,1]=mfe;out[i,h,2]=mae;out[i,h,3]=first
 return out

def source(m):
 p=next(P.parent.glob('R9_JAN_*OUTCOME*20261122.zip' if m==1 else 'R9_FEB_SEP_*OUTCOME*20261122.zip'))
 with zipfile.ZipFile(p) as z:
  def get(suffix):return pd.read_csv(z.open(next(n for n in z.namelist() if n.endswith(suffix) and (m==1 or f'2026-{m:02}/' in n))))
  d=get('INDEPENDENT_OUTCOME_ORACLE_V1.csv');path=get('INTRATRADE_PATH_METRICS_V1.csv');d=d.merge(path,on=['original_row','entry_quote_ordinal','exit_quote_ordinal'],validate='one_to_one').sort_values(['entry_time_msc','entry_quote_ordinal','original_row']);return d
rows=[];pr=[];gaps=[]
for m in range(1,10):
 d=source(m);a=old.ref(m);assert np.array_equal(d.original_row,a[:,0]);q=np.memmap(Q/f'month{m:02}.bin',DT,'r');qt=np.ascontiguousarray(q['t']);b=np.ascontiguousarray(q['b']);ask=np.ascontiguousarray(q['a']);ix=d.entry_quote_ordinal.to_numpy('i8')-1;ex=d.exit_quote_ordinal.to_numpy('i8')-1;assert np.array_equal(qt[ix],d.entry_time_msc) and np.array_equal(qt[ex],d.exit_time_msc);assert np.array_equal(b[ix],np.rint(d.entry_bid_usd*100).astype('i4')) and np.array_equal(ask[ix],np.rint(d.entry_ask_usd*100).astype('i4'));assert np.array_equal(b[ex],np.rint(d.exit_bid_usd*100).astype('i4')) and np.array_equal(ask[ex],np.rint(d.exit_ask_usd*100).astype('i4'))
 hit=np.zeros(len(d),bool)
 if m>=5:
  v=pd.read_csv(R/f'weighted_proposals{m:02}.csv.gz');hit=np.isin(a[:,0],v.target_id[v.target_id>=0]);assert hit.sum()==(v.target_id>=0).sum()
 for name,mask in [('reference_all',np.ones(len(d),bool)),('first',d.leg.to_numpy()==1),('subsequent',d.leg.to_numpy()>1),('matched_reference',hit),('unmatched_reference',~hit if m>=5 else hit)]:
  x=d[mask];
  if len(x)==0:continue
  positive=x.first_net_positive_elapsed_milliseconds>=0;rows.append(dict(month=m,group=name,n=len(x),median_hold_s=float(x.aligned_hold_seconds.median()),median_mfe=float(x.mfe_net_usd.median()),median_mae=float(x.mae_net_usd.median()),median_efficiency=float(x.quote_path_efficiency.median()),positive_within_3s=int((positive&(x.first_net_positive_elapsed_milliseconds<=3000)).sum()),positive_within_8s=int((positive&(x.first_net_positive_elapsed_milliseconds<=8000)).sum()),median_exit_capture=float((x.aligned_net_usd/np.maximum(.0001,x.mfe_net_usd)).median()),over_20s=int((x.aligned_hold_seconds>20).sum())))
 # earlier reference exit gap diagnostics only; never input into deployed features.
 g=a[1:,2]-a[:-1,3];op=a[1:,4]!=a[:-1,4];profit=d.aligned_net_usd.to_numpy()[:-1];mfe=d.mfe_net_usd.to_numpy()[:-1];mae=d.mae_net_usd.to_numpy()[:-1];
 for lab,mask in [('overlap',g<0),('fast_recovery',(g>=0)&(g<=5000)),('later',(g>5000)&(g<=30000)),('slow',g>30000)]:
  for side,z in [('profitable',profit>0),('nonpositive',profit<=0)]:
   sel=mask&z
   if sel.any():gaps.append(dict(month=m,group=lab,previous=side,n=int(sel.sum()),opposite=int((sel&op).sum()),prior_mfe_median=float(np.median(mfe[sel])),prior_mae_median=float(np.median(mae[sel]))))
 # exact directional hypothetical path at admitted quote, not execution.
 sets=[('reference_all',ix,d.side.map({'BUY':1,'SELL':-1}).to_numpy('i1'))]
 if m>=5:
  j=np.searchsorted(qt,v.fill_time_msc.to_numpy(),side='left');assert np.array_equal(qt[j],v.fill_time_msc);k=v.target_id.to_numpy()>=0;s=v.side.to_numpy('i1');sets.extend([('matched_proposal',j[k],s[k]),('unmatched_proposal',j[~k],s[~k])])
 for name,i,s in sets:
  x=fast_path(qt,b,ask,i,s)
  for h,horizon in enumerate((3,8,20)):
   y=x[:,h];valid=np.isfinite(y).all(1);z=y[valid];pr.append(dict(month=m,group=name,horizon_s=horizon,eligible=len(z),n=len(i),positive=int((z[:,0]>0).sum()),favorable_first=int((z[:,3]==1).sum()),adverse_first=int((z[:,3]==-1).sum()),median_end_cents=float(np.median(z[:,0])),median_mfe_cents=float(np.median(z[:,1])),median_mae_cents=float(np.median(z[:,2]))))
 print('lifecycle',m,len(d),flush=True)
pd.DataFrame(rows).to_csv(R/'lifecycle_reference.csv',index=False);pd.DataFrame(pr).to_csv(R/'lifecycle_shadow_paths.csv',index=False);pd.DataFrame(gaps).to_csv(R/'lifecycle_recovery.csv',index=False)
x=pd.DataFrame(pr);g=x.groupby(['group','horizon_s'])[['eligible','positive','favorable_first','adverse_first']].sum();print(g.assign(positive_rate=g.positive/g.eligible,fav_rate=g.favorable_first/g.eligible).to_string())
