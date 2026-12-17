import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='3'
import pathlib, numpy as np,pandas as pd,json,lightgbm as lgb
from prepare import *
P=pathlib.Path(__file__).parent; W=P.parent/'raw'; M=P/'models'; FEE=.02 # explicit historical reference sensitivity; not broker certification
p=np.load(W/'predictions.npz'); econ=p['economic'];surv=p['survival'];prob=p['prob'];offset=0
# Portfolio selection never uses future-path eligibility, and unresolved fills are not fabricated.
# Causal candidate admission: next quote within order lifetime, single open position, no new entry until modeled close confirmation.
def policy_ix(score,margin=0):
 close=score<=margin;return np.where(close.any(axis=1),close.argmax(axis=1),S-1)
def metrics(y,v,age,mae,status,g):
 v=v[g];a=age[g];l=mae[g];o=y['best'][g]/100.;good=o>0;bad=~good
 return dict(n=len(v),sum_gross=float(v.sum()),sum_oracle=float(o.sum()),sum_mae=float(l.sum()),sum_age=float(a.sum()),positive=int((v>0).sum()),loss200=int((v<=-2).sum()),oracle_positive=int(good.sum()),oracle_nonpositive=int(bad.sum()),sum_capture=float(v[good].sum()),sum_oracle_positive=float(o[good].sum()),sum_loss_regret=float((o[bad]-v[bad]).sum()),sum_exit_nonpositive=float(v[bad].sum()),sum_oracle_nonpositive=float(o[bad].sum()),timely=int(status[g].sum()))
def array_out(y,ix):
 a=y['s'][np.arange(len(y)),ix];return dict(v=a['mark']/100.,age=a['age'],mae=a['mae']/100.,ord=a['ord'],status=(a['ord']>=0)&(a['age']<=30000),stage=ix)
def controls(y):
 d={f'event{j}':dict(v=y['bmark'][:,j]/100.,age=y['bage'][:,j],mae=y['bmae'][:,j]/100.,ord=y['bord'][:,j],status=y['bstatus'][:,j]==1) for j in range(4)}
 d['fixed28']=array_out(y,np.full(len(y),S-1));return d
configs={}
for name in ('economic','survival','hybrid'):
 for margin in (-.04,0.,.04):configs[f'{name}_{margin:+.2f}']=(name,margin)
def candidates(y,sl):
 e=econ[sl];s=surv[sl];hy=np.where(y['s']['observed'][:,:-1]>2,e,s);out=controls(y)
 for name,(kind,margin) in configs.items():out[name]=array_out(y,policy_ix({'economic':e,'survival':s,'hybrid':hy}[kind],margin))
 return out
rows=[];allrows=[];cache=[]
for m in range(1,10):
 q,k,y,mp=load(m);sl=slice(offset,offset+len(y));offset+=len(y); out=candidates(y,sl);cache.append((m,sl))
 for src in ('LN41','LN42'):
  i=mp[src];t=mp[src+'_t'];f=q['t'][k['ord'][i]];g=(y['valid'][i]==1)&(f-t<=2000);emb=(t%DAY>=120000)&(f%DAY<DAY-32000)
  for name,pred in out.items():
   for block,b in [('all',np.ones(len(i),bool)),('cal',emb&(t//DAY%5==0)),('diag',emb&(t//DAY%5==1))]:
    ii=i[g&b];assert pred['status'][ii].all();assert (pred['v'][ii]<=y['best'][ii]/100.+1e-9).all(); r=metrics(y,pred['v'],pred['age'],pred['mae'],pred['status'],ii);rows.append(dict(month=m,source=src,block=block,policy=name,entries=int(b.sum()),**r))
   allrows.append(dict(month=m,source=src,policy=name,proposals=len(i),timely=int(pred['status'][i].sum()),unresolved=int((~pred['status'][i]).sum())))
df=pd.DataFrame(rows);df.to_csv(P/'hold_monthly.csv',index=False);g=df.groupby(['source','block','policy']).sum(numeric_only=True).drop(columns='month');n=g.n
for key in ['gross','oracle','mae']:g['mean_'+key]=g['sum_'+key]/n
g['net_after_fee']=g.sum_gross-FEE*n;g['mean_net_after_fee']=g.mean_gross-FEE;g['positive_pct']=100*g.positive/n;g['loss200_pct']=100*g.loss200/n;g['mean_hold_s']=g.sum_age/n/1000;g['capture_ratio']=g.sum_capture/g.sum_oracle_positive;g['loss_regret']=g.sum_loss_regret/g.oracle_nonpositive;g['nonpositive_exit']=g.sum_exit_nonpositive/g.oracle_nonpositive;g.to_csv(P/'hold_summary.csv');pd.DataFrame(allrows).to_csv(P/'deadline_all.csv',index=False)
cal=g.loc[('LN41','cal')];new=cal.loc[list(configs)].mean_gross.idxmax();control=cal.loc[['fixed28','event0','event1','event2','event3']].mean_gross.idxmax();sel={'selected_new':new,'calibration_control':control,'fee_sensitivity_usd_per_1oz':FEE};(P/'selection.json').write_text(json.dumps(sel,indent=2));print(sel,flush=True);print(g.loc[('LN41','diag'),['n','mean_gross','loss200_pct','nonpositive_exit','capture_ratio','mean_hold_s']].to_string(),flush=True)
# Integrate a causal pre-entry router fitted on actual modeled post-entry reward from the selected management policy.
# No need to regenerate proposal model or entry clocks; alternative direction is scored on the SAME entry anchor.
xs=[];ys=[];e_cache=[]
def entry_features(k,y,mp):
 a=np.zeros((len(k),2),np.float32);a[mp['LN41'],0]=1;a[mp['LN42'],1]=1;return np.column_stack([y['entry'],a,a.reshape(-1,2,2)[:,::-1,:].reshape(-1,2)])
for m,sl in cache:
 q,k,y,mp=load(m);out=candidates(y,sl);v=out[new];d=q['t'][k['ord']-1];f=q['t'][k['ord']];x=entry_features(k,y,mp);fit=(d//DAY%5==2)&(d%DAY>=120000)&(f%DAY<DAY-32000)&(f-d<=2000)&(y['valid']==1)&v['status'];xs.append(x[fit]);ys.append(np.clip(v['v'][fit]-FEE,-10,10))
xx=np.concatenate(xs);yy=np.concatenate(ys);router=lgb.train(dict(objective='regression',verbosity=-1,learning_rate=.08,num_leaves=19,min_data_in_leaf=200,max_bin=63,lambda_l2=20.,num_threads=3,seed=431,force_col_wise=True),lgb.Dataset(xx,label=yy),num_boost_round=60);router.save_model(str(M/'entry.txt'));print('router fit',len(xx),flush=True)
# Integrated all-proposal chronology with one position. Invalid paths are not removed before decisions.
# A late forced close is explicitly a deadline failure, with next actual quote used for stress accounting;
# terminal unresolved exposure has no fabricated P&L. Reset monthly; no margin assumptions.
def portfolio(q,k,y,pred,ii,block):
 ii=np.asarray(ii);dec=q['t'][k['ord'][ii]-1];fill=q['t'][k['ord'][ii]];b=np.ones(len(ii),bool) if block=='all' else (dec%DAY>=120000)&(fill%DAY<DAY-32000)&(dec//DAY%5==(0 if block=='cal' else 1));ii=ii[b];ii=ii[np.argsort(k['ord'][ii],kind='stable')];busy=-1;skipped=expired=late=unresolved=gap=0;ledger=[];trades=[]
 for i in ii:
  o=int(k['ord'][i]);s=int(k['side'][i]);if_busy=o-1<busy
  if if_busy:skipped+=1;continue
  if q['t'][o]-q['t'][o-1]>2000:expired+=1;continue
  z=int(pred['ord'][i]);timely=bool(pred['status'][i]);isgap=not bool(y['valid'][i]);gap+=isgap
  if not timely:
   late+=1;z=int(np.searchsorted(q['t'],q['t'][o]+30000,'right'))
   if z>=len(q):unresolved+=1;busy=len(q)+1;ledger.append((i,o,-1,s,np.nan,0,0,isgap));continue
  busy=z;v=(q['b'][z]-q['a'][o] if s==1 else q['b'][o]-q['a'][z])/100.;assert z>o
  if timely:assert abs(v-pred['v'][i])<1e-9
  ledger.append((i,o,z,s,v,int(timely),int(q['t'][z]-q['t'][o]),isgap));trades.append(v)
 v=np.asarray(trades);eq=np.r_[0,np.cumsum(v-FEE)];dd=float(np.max(np.maximum.accumulate(eq)-eq));return dict(proposals=len(ii),admitted=len(ledger),completed=len(v),busy_skipped=skipped,order_expired=expired,deadline_failures=late,terminal_unresolved=unresolved,full_path_unverified=gap,gross=float(v.sum()),net=float((v-FEE).sum()),booked_dd=dd,wins=int((v>FEE).sum())),ledger
ports=[];entry_qa=[];ledgers={}
for m,sl in cache:
 q,k,y,mp=load(m);out=candidates(y,sl);x=entry_features(k,y,mp);score=router.predict(x,num_threads=3);a=mp['LN41'];b=mp['LN42'];opp=a^1;contrast=score[opp]-score[a];base=np.unique(np.r_[a//2,b//2]);choice=base*2+(score[base*2+1]>score[base*2]);
 # baseline fixed-clock plus independent model override; union candidate clock is a separate higher-volume research lane
 cases={'LN41_event0':(a,'event0'),'LN41_control':(a,control),'LN41_new':(a,new),'LN42_new':(b,new),'union_new':(choice,new)}
 for mar in (.02,.05,.10,.20):cases[f'LN41_router_{mar:.2f}']=(np.where(contrast>mar,opp,a),new)
 for name,(ii,pol) in cases.items():
  for block in ('all','cal','diag'):
   r,l=portfolio(q,k,y,out[pol],ii,block);ports.append(dict(month=m,block=block,policy=name,hold_policy=pol,**r))
   if block=='all':ledgers[(m,name)]=l
 # fit A/B discrimination on diagnostic original LN41 timestamps, alternative signs observed in research only
 d=q['t'][k['ord'][a]-1];f=q['t'][k['ord'][a]];gg=(d//DAY%5==1)&(d%DAY>=120000)&(f%DAY<DAY-32000)&(y['valid'][a]==1)&(y['valid'][opp]==1)&(f-d<=2000)
 diff=out[new]['v'][opp]-out[new]['v'][a]; entry_qa.append(dict(month=m,n=int(gg.sum()),better_direction_correct=int(((contrast[gg]>0)==(diff[gg]>0)).sum()),ties=int((diff[gg]==0).sum()),corr=float(np.corrcoef(contrast[gg],diff[gg])[0,1])))
 print('portfolio month',m,flush=True)
pd.DataFrame(entry_qa).to_csv(P/'entry_router_grade.csv',index=False);d=pd.DataFrame(ports);d.to_csv(P/'portfolio_monthly.csv',index=False);summary=d.groupby(['block','policy']).agg({**{c:'sum' for c in ['proposals','admitted','completed','busy_skipped','order_expired','deadline_failures','terminal_unresolved','full_path_unverified','gross','net','wins']},'booked_dd':'max'});summary['mean_net']=summary.net/summary.completed;summary['win_pct']=100*summary.wins/summary.completed;summary.to_csv(P/'portfolio_summary.csv');print(summary.loc['diag'].to_string(),flush=True)
# Select integrated contender using only calibration total net among new variants; don't treat it as promotion.
qcal=summary.loc['cal'];newnames=[n for n in qcal.index if n not in ('LN41_event0','LN41_control')];win=qcal.loc[newnames].net.idxmax();sel.update(integrated_calibration_candidate=win,entry_router_fit_rows=len(xx));(P/'selection.json').write_text(json.dumps(sel,indent=2));print('integrated cal choice',win,flush=True)
# Preserve compact all-month selected ledger and source baseline, not raw data/caches.
for m in range(1,10):
 for name in ['LN41_event0',win]:
  l=ledgers[(m,name)];pd.DataFrame(l,columns=['path_index','entry_ordinal','exit_ordinal','side','gross_usd_per_oz','timely','duration_ms','full_path_unverified']).to_csv(P/f'ledger_{name}_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':4})
