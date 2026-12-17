import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from common import *
import json,pathlib
P=pathlib.Path(__file__).parent;W=P.parent/'raw';p=np.load(W/'direct_predictions.npz');pred={n:p[n] for n in p.files};offset=0;rows=[];data=[]
for m in range(1,10):
 q,k,y,mp=load(m);sl=slice(offset,offset+len(y));offset+=len(y);outs=controls(y)
 for n,x in pred.items():
  for th in [.35,.50,.65]:
   hit=x[sl]>=th;ix=np.where(hit.any(axis=1),hit.argmax(axis=1),S-1);outs[f'{n}_{th:.2f}']=array_out(y,ix)
 for src in ['LN41','LN42']:
  i=mp[src];t=mp[src+'_t'];f=q['t'][k['ord'][i]];g=(y['valid'][i]==1)&(f-t<=2000);emb=(t%DAY>=120000)&(f%DAY<DAY-32000)
  for name,z in outs.items():
   for block,b in [('all',np.ones(len(i),bool)),('cal',emb&(t//DAY%5==0)),('diag',emb&(t//DAY%5==1))]:
    j=i[g&b];assert z['status'][j].all();assert (z['v'][j]<=y['best'][j]/100.+1e-9).all();rows.append(dict(month=m,source=src,block=block,policy=name,entries=int(b.sum()),**metrics(y,z['v'],z['age'],z['mae'],z['status'],j)))
 data.append((m,sl))
d=pd.DataFrame(rows);d.to_csv(P/'direct_monthly.csv',index=False);g=d.groupby(['source','block','policy']).sum(numeric_only=True).drop(columns='month');n=g.n
for k in ['gross','oracle','mae']:g['mean_'+k]=g['sum_'+k]/n
g['mean_net_after_fee']=g.mean_gross-FEE;g['positive_pct']=100*g.positive/n;g['loss200_pct']=100*g.loss200/n;g['mean_hold_s']=g.sum_age/n/1000;g['capture_ratio']=g.sum_capture/g.sum_oracle_positive;g['loss_regret']=g.sum_loss_regret/g.oracle_nonpositive;g['nonpositive_exit']=g.sum_exit_nonpositive/g.oracle_nonpositive;g.to_csv(P/'direct_summary.csv');cal=g.loc[('LN41','cal')];sel=cal.loc[[n for n in cal.index if n.startswith('direct')]].mean_gross.idxmax();print('selected direct',sel,flush=True);print(g.loc[('LN41','cal'),['n','mean_gross','loss200_pct','nonpositive_exit','capture_ratio','mean_hold_s']].to_string(),flush=True);print(g.loc[('LN41','diag'),['n','mean_gross','loss200_pct','nonpositive_exit','capture_ratio','mean_hold_s']].to_string(),flush=True)
# Direct selected integrated same entry timestamps (fixed LN41 and LN42); no extra router tuning.
name,th=sel.rsplit('_',1);th=float(th);ports=[]
for m,sl in data:
 q,k,y,mp=load(m);hit=pred[name][sl]>=th;ix=np.where(hit.any(axis=1),hit.argmax(axis=1),S-1);z=array_out(y,ix)
 for src in ['LN41','LN42']:
  for b in ['all','cal','diag']:
   r,l=portfolio(q,k,y,z,mp[src],b);ports.append(dict(month=m,block=b,policy=src+'_direct',hold_policy=sel,**r))
  if src=='LN41':
   r,l=portfolio(q,k,y,z,mp[src],'all');pd.DataFrame(l,columns=['path_index','entry_ordinal','exit_ordinal','side','gross_usd_per_oz','timely','duration_ms','full_path_unverified']).to_csv(P/f'direct_ledger_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':4})
d=pd.DataFrame(ports);d.to_csv(P/'direct_portfolio_monthly.csv',index=False);s=d.groupby(['block','policy']).agg({**{c:'sum' for c in ['proposals','admitted','completed','busy_skipped','order_expired','deadline_failures','terminal_unresolved','full_path_unverified','gross','net','wins']},'booked_dd':'max'});s['mean_net']=s.net/s.completed;s['win_pct']=100*s.wins/s.completed;s.to_csv(P/'direct_portfolio_summary.csv');print(s.to_string(),flush=True);(P/'direct_selection.json').write_text(json.dumps({'selected_direct':sel,'fee_sensitivity_usd_per_1oz':FEE},indent=2))
