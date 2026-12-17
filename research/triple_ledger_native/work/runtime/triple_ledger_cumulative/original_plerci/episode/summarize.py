from predict import *
import hashlib,zipfile
keys=['month','period','key','latency'];base=pd.read_csv(D.parent/'plerci_capital/all_fresh_accounts.csv').query('policy=="admission" and month>=4').copy();base['policy']='PLERCI12';base['cliff_actions']=0
parts=[base]
for name,files in [('PLERCI15',[P/f'adaptive_cash_guard_{m:02}.csv' for m in range(4,10)]),('latch',[D/f'full_{m:02}_6.csv' for m in range(4,10)]),('debt',[D/f'full_{m:02}_7.csv' for m in range(4,10)]),('shadow',[D/f'shadow_{m:02}_day.csv' for m in range(4,10)]),('router_short',[D/f'route_short_{m:02}.csv' for m in range(5,10)]),('router_wide',[D/f'route_wide_{m:02}.csv' for m in range(5,10)])]:
 d=pd.concat([pd.read_csv(f) for f in files],ignore_index=True);d['policy']=name;assert not d.duplicated(keys).any();parts.append(d)
allx=pd.concat(parts,ignore_index=True);allx['positive']=allx.net>0;allx['negative']=allx.net<0;allx['no_trade']=allx.closed==0
allx.to_csv(D/'all_accounts.csv',index=False);s=allx.groupby(['policy','period','latency']).agg(n=('net','size'),positive=('positive','sum'),negative=('negative','sum'),no_trade=('no_trade','sum'),min_equity=('min_equity','min'),net=('net','sum'),gross_win=('gross_win','sum'),gross_loss=('gross_loss','sum'),closed=('closed','sum'),late=('late','sum'),stopout=('stopout','sum'),actions=('cliff_actions','sum')).reset_index();s.to_csv(D/'matched_summary.csv',index=False)
b=allx.query('policy=="PLERCI12"');p=allx.query('policy!="PLERCI12"').merge(b[keys+['net','min_equity','gross_loss','gross_win','closed','late']],on=keys,suffixes=('','_base'),validate='many_to_one');p['delta_net']=p.net-p.net_base;p['rescued']=(p.net_base<0)&(p.net>=0);p['new_failure']=(p.net_base>=0)&(p.net<0);p['persisting_failure']=(p.net_base<0)&(p.net<0);p[(p.period=='day')&(p.rescued|p.new_failure|p.persisting_failure)].to_csv(D/'failure_transitions.csv',index=False)
t=pd.read_csv(D.parent/'plerci_capital/source_grading.csv').query('policy=="admission"')[keys+['target_trades','target_gross_win','target_gross_loss','target_net','target_avg_win','target_avg_loss','target_net_per_trade']];g=allx.merge(t,on=keys,validate='many_to_one');g['net_per_trade']=g.net/g.closed.replace(0,np.nan);valid=(g.closed>0)&(g.target_trades>0)
for k in ['gross_win','gross_loss','net','avg_win','avg_loss','net_per_trade']:g[k+'_pass']=valid&(g[k]>=g['target_'+k])
g['avg_win_pass']&=g.wins>0;g['avg_loss_pass']&=g.losses>0;cols=[k+'_pass' for k in ['gross_win','gross_loss','net','avg_win','avg_loss','net_per_trade']];g['all_six_pass']=g[cols].all(axis=1);cols+=['all_six_pass'];g.to_csv(D/'source_grading.csv',index=False);gc=g.groupby(['policy','period','latency']).agg(n=('key','size'),**{k:(k,'sum') for k in cols}).reset_index();gc.to_csv(D/'grading_counts.csv',index=False)
# Recompute common maturity clock (not per-arm reserve clock), and keep descriptive short episode statistics separately.
raw=[];labeled=[]
for m in range(4,10):
 d,a=labels(m);labeled.append(d);raw.append(a)
e=pd.concat(raw,ignore_index=True);d=pd.concat(labeled,ignore_index=True);e['negative']=(e.net<0).astype(int);e['no_access']=(e.access==0).astype(int);e['no_trade']=(e.closed==0).astype(int);r=e.groupby(['horizon','mode']).agg(n=('net','size'),avg_net=('net','mean'),negative=('negative','sum'),no_access=('no_access','sum'),restored=('restored','sum'),min_equity=('min_equity','min'),no_trade=('no_trade','sum'),closed=('closed','sum'),gross_loss=('gross_loss','sum'),late=('late','sum'),actions=('cliff_actions','sum'),stopout=('stopout','sum')).reset_index();r.to_csv(D/'episode_summary.csv',index=False)
# Actual out-of-month prediction error vs historical per-arm/horizon mean. Exact saved model prediction check and rolling router test.
results=[];qv=[]
for m in range(5,10):
 for kind in ['short','wide']:
  z=pd.read_csv(D/f'pred_{kind}_{m:02}.csv');train=d[(d.month<m)&(d.maturity<int(R.qload(m)['t'][0]))];
  if kind=='short':train=train[train.horizon==120000]
  for arm in ARMS:
   a=z[z.arm==arm];tr=train[train.arm==arm];pred=a['p_net'].to_numpy();mean=tr.groupby('horizon').net.mean();ref=a.horizon.map(mean).fillna(tr.net.mean()).to_numpy();qv.append(dict(month=m,kind=kind,arm=arm,n=len(a),model_abs_error=float(abs(pred-a.net).sum()),constant_abs_error=float(abs(ref-a.net).sum())))
  for h in sorted(z.horizon.unique()):
   v=z[z.horizon==h];starts=v[v.arm==5].start.to_numpy();x=v[v.arm==5][[c for c in v if c.startswith('x')]].to_numpy('f4');pred=infer(m,kind,x,h);chosen=select(pred);
   if kind=='wide':chosen=np.where(chosen==select(infer(m,kind,x,300000 if h==120000 else 120000)),chosen,0)
   for arm in ARMS:
    a=v[v.arm==arm].set_index('start').loc[starts];pred_saved=a[['p_'+k for k in HEADS]].to_numpy();assert np.allclose(pred[arm],pred_saved,atol=1e-10,rtol=1e-10), (m,kind,arm,np.max(abs(pred[arm]-pred_saved)))
   a=e[(e.month==m)&(e.horizon==h)&e.start.isin(starts)];chosen_series=pd.Series(chosen,index=starts);sel=a[a['mode']==a.start.map(chosen_series)];ref=a[a['mode']==0];assert len(sel)==len(ref)==len(starts)*4;results.append(dict(month=m,kind=kind,horizon=h,starts=len(starts),selected=int((chosen!=0).sum()),scenarios=len(sel),net=sel.net.sum(),control_net=ref.net.sum(),negative=int((sel.net<0).sum()),control_negative=int((ref.net<0).sum()),no_access=int((sel.access==0).sum()),control_no_access=int((ref.access==0).sum()),min_equity=sel.min_equity.min(),control_min_equity=ref.min_equity.min(),late=int(sel.late.sum()),control_late=int(ref.late.sum()),restored=int(sel.restored.sum()),control_restored=int(ref.restored.sum())))
pd.DataFrame(results).to_csv(D/'router_episode_results.csv',index=False);pd.DataFrame(qv).to_csv(D/'forecast_comparison.csv',index=False)
# Source-ledger ordered 3-closure paths, not a live trading policy; no new source reconstruction.
orig=pd.read_pickle('/tmp/early_source.pkl');assert len(orig)==244372 and orig.original_row.is_unique and round(orig.net.sum()*100)==31917223
src=orig[orig.strict & (orig.overlaps_any_other_mapped_trade==0)&(orig.borrowed_time_outside_nonoverlap_partition==0)].copy();assert len(src)==154689;src['day']=pd.to_datetime(src.exit_time_msc,unit='ms').dt.strftime('%Y-%m-%d');rows=[]
for (m,day),a in src.groupby(['month','day']):
 a=a.sort_values(['exit_time_msc','exit_quote_ordinal','original_row']);net=a.net.to_numpy();n=max(0,len(net)-2)
 if not n:continue
 seq=np.column_stack([net[:n],net[1:n+1],net[2:n+2]]);sign=np.where(seq>0,2,np.where(seq<0,1,0));code=sign@np.array([9,3,1]);dd=np.maximum(0,-np.cumsum(seq,axis=1).min(1));
 for i in np.unique(code):
  v=code==i;rows.append(dict(month=m,day=day,sequence=''.join('BLW'[k] for k in [i//9,(i//3)%3,i%3]),n=int(v.sum()),mean_final_cash=float(seq[v].sum(1).mean()),mean_adverse_reserve=float(dd[v].mean()),max_adverse_reserve=float(dd[v].max()),reserve_loss_1=int((dd[v]>=1).sum()),reserve_loss_2=int((dd[v]>=2).sum()),reserve_loss_5=int((dd[v]>=5).sum())))
pd.DataFrame(rows).to_csv(D/'source_closure_chain_atlas.csv',index=False)
print('ACCOUNT',s.to_string(index=False));print('EPISODE',r.to_string(index=False));print('ROUTER',pd.DataFrame(results).groupby(['kind','horizon'])[['starts','selected','scenarios','net','control_net','negative','control_negative','no_access','control_no_access','late','control_late']].sum().to_string());print('FORECAST',pd.DataFrame(qv).groupby('kind')[['n','model_abs_error','constant_abs_error']].sum().to_string());print('GRADE',gc.query('latency==0 and period=="day"').to_string(index=False));print('SOURCE_CHAIN',len(src),sum(r['n'] for r in rows))
