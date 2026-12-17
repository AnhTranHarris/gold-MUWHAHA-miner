"""Independent aggregation, prefix tests and execution receipt verification."""
from train import *
import zipfile
B=R/'whatif_v3/benchmark_comparison.csv'
months=range(1,10)
def cat(pattern):return pd.concat([pd.read_csv(D/(pattern.format(m))) for m in months],ignore_index=True)
full=pd.concat([cat('full_{:02}.csv'),cat('watch_full_{:02}.csv')],ignore_index=True).fillna({'watchdog':0,'diag_stale_watchdog':0})
assert len(full)==171 and (full.groupby(['policy','latency']).scheduled.sum()==613538).all();assert (full.groupby(['policy','latency']).diag_ticks.sum()==71794750).all();assert (full.diag_remaining_open==0).all()
cols=['scheduled','closed','wins','losses','gross_win','gross_loss','net','early','watchdog','late','gap','margin_reject','capacity_reject','stopout','deadline_entry_block']
summary=full.sort_values('month').groupby(['policy','latency']).agg({**{c:'sum' for c in cols},'min_equity':'min','max_drawdown':'max','max_dd_pct':'max','min_free':'min','min_margin_level':'min','worst':'min','max_hold':'max','ending_balance':'last'}).reset_index();summary['avg_win']=summary.gross_win/summary.wins;summary['avg_loss']=summary.gross_loss/summary.losses;summary['net_per_trade']=summary.net/summary.closed;summary.to_csv(D/'full_summary.csv',index=False);full.to_csv(D/'monthly_full.csv',index=False)
daily=pd.concat([cat('daily_{:02}.csv'),cat('watch_daily_{:02}.csv')],ignore_index=True).fillna({'watchdog':0});daily['week']=(pd.to_datetime(daily.day)-pd.to_timedelta(pd.to_datetime(daily.day).dt.weekday,unit='d')).dt.strftime('%Y-%m-%d');daily['month_label']=daily.day.str[:7];daily['all']='Jan-Sep source rows';aggcols=[c for c in cols if c in daily];period=[]
for period_name,col in [('all','all'),('month','month_label'),('week','week'),('day','day')]:
 a=daily.groupby(['policy','latency',col])[aggcols].sum().reset_index().rename(columns={col:'key'});a['period']=period_name;a['avg_win']=a.gross_win/a.wins.replace(0,np.nan);a['avg_loss']=a.gross_loss/a.losses.replace(0,np.nan);a['net_per_trade']=a.net/a.closed.replace(0,np.nan);period.append(a)
econ=pd.concat(period,ignore_index=True);econ.to_csv(D/'period_economics.csv',index=False)
b=pd.read_csv(B);b=b[(b.policy=='hft07_hft09')&(b.latency==0)&(b.cohort=='all_schedule')&(b.basis=='observed_fills')&(b.scope=='mapped_full')];assert not b.duplicated(['period','key']).any();b=b[['period','key','net_usd','gross_winning_usd','gross_losing_usd','avg_win_usd','avg_loss_usd','net_per_trade_usd']];grade=econ.merge(b,on=['period','key'],how='left',validate='many_to_one');assert grade.net_usd.notna().all();tests={'net_pass':('net','net_usd'),'gross_win_pass':('gross_win','gross_winning_usd'),'loss_ceiling_pass':('gross_loss','gross_losing_usd'),'avg_win_pass':('avg_win','avg_win_usd'),'avg_loss_pass':('avg_loss','avg_loss_usd'),'net_per_trade_pass':('net_per_trade','net_per_trade_usd')}
for k,(a,c) in tests.items():grade[k]=grade[a]>=grade[c]-1e-8
# All criteria mandatory; absent trades never pass mean tests.
grade['all_six_pass']=grade[list(tests)].all(axis=1);grade.to_csv(D/'benchmark_comparison.csv',index=False);g=grade.groupby(['policy','latency','period']).agg(periods=('key','size'),positive=('net',lambda x:(x>0).sum()),**{k:(k,'sum') for k in [*tests,'all_six_pass']}).reset_index();g.to_csv(D/'grading_counts.csv',index=False)
raw=pd.concat([cat('fresh_{:02}.csv'),cat('watch_fresh_{:02}.csv')],ignore_index=True).fillna({'watchdog':0});f=raw.sort_values('month').groupby(['period','key','policy','latency']).agg({**{c:'sum' for c in cols},'min_equity':'min','max_dd_pct':'max','max_drawdown':'max','ending_balance':'last','min_margin_level':'min','worst':'min','max_hold':'max','min_free':'min'}).reset_index();assert len(f)==2892;assert (f.groupby(['policy','latency','period']).scheduled.sum()==613538).all();f.to_csv(D/'fresh_account_cohorts.csv',index=False)
freshsum=f.groupby(['period','policy','latency']).agg(cohorts=('key','size'),early=('early','sum'),watchdog=('watchdog','sum'),min_equity=('min_equity','min'),max_dd_pct=('max_dd_pct','max'),net=('net','sum'),gross_loss=('gross_loss','sum'),stopouts=('stopout','sum'),late=('late','sum'),closed=('closed','sum'),margin_reject=('margin_reject','sum'),eq_below_80=('min_equity',lambda x:(x<80).sum()),negative=('net',lambda x:(x<0).sum()),positive=('net',lambda x:(x>0).sum()),no_trades=('closed',lambda x:(x==0).sum()),median_min_equity=('min_equity','median')).reset_index();freshsum.to_csv(D/'fresh_account_summary.csv',index=False)
attr=pd.concat([cat('attribution_{:02}.csv'),cat('watch_attribution_{:02}.csv')]);attr.to_csv(D/'paired_attribution.csv',index=False)
w=pd.concat([pd.read_csv(D/f'failure_witness_{m:02}.csv') for m in months if (D/f'failure_witness_{m:02}.csv').stat().st_size>1],ignore_index=True);w.to_csv(D/'fresh_account_failure_witnesses.csv',index=False)
# Independent execution checks on every changed full schedule receipt; first eligible subsequent observed quote.
checks=[];rng=np.random.default_rng(19);fore=[];features=[];modelchecks=[];source_count=0
for m in months:
 q=qload(m);n=len(q);z=np.load(V/f'execution_{m:02}.npz');f=z['fill_ordinal'];side=z['correct_side'];e=np.load(TMP/f'target{m:02}.npz');a=np.load(TMP/f'early{m:02}.npz');tp=np.load(TMP/f'tail_pred{m:02}.npz')['pred'];x=e['x'];j=e['j'];ii=e['i'];sel=rng.choice(len(j),size=128,replace=False)
 for k in sel:
  i=ii[k];o,jj,xx=feat(q[:j[k]+1],f[i:i+1],side[i:i+1]);assert jj[-1]==j[k];assert np.array_equal(xx[-1],x[k]);features.append(dict(month=m,entry=int(i),ordinal=int(j[k]),prefix_equal=True))
 for path in sorted(TMP.glob(f'diff_{m:02}_*.npz')):
  data=np.load(path);ix=data['i'];out=data['o'];u=out[:,14].astype(bool);o=out[u];i=ix[u];fq=f[i];ss=side[i];lat=int(path.stem.split('_')[-1]);ncheck=len(o);q2=q
  if len(o) and o[:,1].max()>=len(q):q2=np.concatenate([q,qload(m+1)[:1]])
  if len(o):
   expected=np.searchsorted(q2['t'],o[:,3]+lat,'left');tim=o[:,2]<0;expected[~tim]=np.maximum(expected[~tim],o[~tim,2]+1);expected[tim]=np.maximum(expected[tim],np.searchsorted(q2['t'],o[tim,3],'right'));assert np.array_equal(expected,o[:,1]),path;assert np.array_equal(q2['t'][expected],o[:,4]);assert np.array_equal(o[:,5],np.where(ss,q2['b'][fq]-q2['a'][expected]-2,q2['b'][expected]-q2['a'][fq]-2));assert np.array_equal(o[:,7],(o[:,4]-q2['t'][fq]>=30000).astype('i8'))
   # Watchdog requests must arise exactly 2000ms after an actual prior quote, with negative last mark.
   watch=o[:,15]==2
   if watch.any():
    last=np.searchsorted(q2['t'],o[watch,3],'left')-1;assert np.array_equal(q2['t'][last]+2000,o[watch,3]);assert (np.where(ss[watch],q2['b'][fq[watch]]-q2['a'][last]-2,q2['b'][last]-q2['a'][fq[watch]]-2)<0).all()
  checks.append(dict(month=m,scenario=path.stem,changed_rows=len(ix),verified_exits=ncheck,verified_watchdog=int((o[:,15]==2).sum())))
 if m>1:source_count+=len(np.load(TMP/f'source{m:02}.npz')['i'])
 if m>=3:
  good=e['valid'];y=np.load(TMP/f'tail_labels{m:02}.npz')['y'];fore.append(dict(month=m,all_candidate_events=len(x),source_gate_events=int(a['c1'].sum()),transfer_gate_events=int(a['c2'].sum()),joint_gate_events=int(a['c3'].sum()),q95_coverage=float(np.mean(y[good,0]<=tp[good,0])),nonrecovery_observed=float(np.mean(y[good,1]>=30)),nonrecovery_predicted=float(tp[good,2].mean()),prior_month=m-1,evaluation_labeled_rows=int(good.sum())))
  # Verify predictions loaded from serialized independent heads, on random rows only.
  for name,cols2,predname in [('source',list(range(24)),'p1'),('transfer',list(range(34)),'p2')]:
   for s in [0,1]:
    ix=sel[x[sel,16]==s]
    for k in range(3):
     model=lgb.Booster(model_file=str(D/f'{name}_{m:02}_{s}_{k}.txt'));pr=model.predict(x[ix][:,cols2],num_threads=1);assert np.allclose(pr,a[predname][ix,k],rtol=1e-6,atol=1e-6);modelchecks.append(dict(month=m,model=name,side=s,head=k,n=len(ix)))
 print('VERIFIED',m,flush=True)
pd.DataFrame(checks).to_csv(D/'execution_verification.csv',index=False);pd.DataFrame(features).to_csv(D/'prefix_verification.csv',index=False);pd.DataFrame(fore).to_csv(D/'forward_calibration.csv',index=False);pd.DataFrame(modelchecks).to_csv(D/'model_reload_verification.csv',index=False)
print('source observations',source_count,'features',sum(len(np.load(TMP/f'target{m:02}.npz')['j']) for m in months),'changed executions',sum(x['verified_exits'] for x in checks),'prefix checks',len(features),'model reload',sum(x['n'] for x in modelchecks));print(summary[['policy','latency','net','gross_loss','late','watchdog','early']].to_string(index=False));print(g[(g.policy=='watchdog')&(g.latency==0)].to_string(index=False));print(freshsum[(freshsum.period=='day')&(freshsum.latency==0)].to_string(index=False))
