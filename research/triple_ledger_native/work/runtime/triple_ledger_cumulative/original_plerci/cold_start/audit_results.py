from joint import *
rows=[];w=pd.read_csv(D.parent/'plerci_release/witness_branches.csv');w=w[w.key.isin(['2026-03-17','2026-04-09'])].copy()
for m,a in w.groupby('month'):
 q=R.qload(int(m));j=np.ascontiguousarray(a.ordinal,'i4');s=np.ascontiguousarray(a.x0,'i1');v=np.empty((len(a),15),'f8');LIB.regime_batch(q.ctypes.data,j.ctypes.data,s.ctypes.data,len(a),v.ctypes.data);a[REG]=v;mod=Joint(int(m))
 for r in a.to_dict('records'):
  x=np.array([r[f'x{i}'] for i in range(60)],'f8');act=int(r['action']);rec={k:r[k] for k in ['month','key','latency','parent','ordinal','action','net','base_net','eq','base_eq','late','base_late','x1','x2','x3','x7','x8']};rec['viable']=int(r['net']>=0 and r['late']<=r['base_late']);rec['parent_action']=mod.parent_decision(act,x[mod.bidx]) if mod.parent is not None else 0
  for kind in ['base','regime','joint_natural','joint_stress']:
   if kind.startswith('joint'):
    if (kind,act) not in mod.jflat:continue
    p=mod.jflat[(kind,act)](x[mod.aidx]);gates=[p[0]>p[1],p[2]>0,p[3]<=1e-9,p[4]<=1e-9,p[6]>=p[7]];names=['benefit_over_harm','utility','deficit','deadline','rescue_over_harm'];heads=JH
   else:
    if (act,kind) not in mod.flat:continue
    p=mod.predict(act,x[mod.bidx if kind=='base' else mod.aidx].astype('f4')[None],kind)[0];gates=[p[0]>p[1],p[2]>0,p[3]>0,p[4]>=-1e-9,p[5]<=1e-9,p[6]<=1e-9,p[7]<=1e-9];names=['rescue_over_harm','parent_reserve','utility','equity','deadline','chain','access'];heads=CORE if kind=='base' else HEADS
   rows.append(dict(**rec,kind=kind,selected=int(all(gates)),failed_gates=';'.join(n for n,g in zip(names,gates) if not g),**{f'p_{h}':p[i] for i,h in enumerate(heads)}))
a=pd.DataFrame(rows);a.to_csv(D/'remaining_witness_predictions.csv',index=False)
z=a.groupby(['key','latency','kind']).agg(events=('viable','size'),viable=('viable','sum'),selected=('selected','sum'));v=a[a.viable==1];g=[]
for kind,b in v.groupby('kind'):
 for k in sorted(set(';'.join(b.failed_gates).split(';'))-set([''])):g.append(dict(kind=kind,gate=k,viable_events_rejected=int(b.failed_gates.str.split(';').map(lambda x:k in x).sum()),total_viable=len(b)))
pd.DataFrame(g).to_csv(D/'witness_gate_summary.csv',index=False);z.reset_index().to_csv(D/'remaining_witness_summary.csv',index=False);print(z.to_string());print(pd.DataFrame(g).to_string(index=False))
# Aggregate the completed matched daily accounts; never treat no-trade cohorts as profitable.
x=pd.concat([pd.read_csv(D/f'daily{m:02}.csv') for m in [3,4,5]],ignore_index=True);x['delta']=x.net-x.base_net;x['loss_delta']=x.gross_loss-x.base_loss;x['neg']=x.net<0;x['pos']=x.net>0;x['no_trade']=x.closed==0;x['base_neg']=x.base_net<0
assert not x.duplicated(['month','key','latency','kind']).any();assert len(x)==1792;assert x.groupby('kind').size().eq(256).all()
x.to_csv(D/'all_daily.csv',index=False);a=x.groupby(['month','kind']).agg(scenarios=('net','size'),net_delta=('delta','sum'),gross_loss_delta=('loss_delta','sum'),negative=('neg','sum'),positive=('pos','sum'),no_trade=('no_trade','sum'),minimum_equity=('min_equity','min'),deadline_breaches=('late','sum'),release_actions=('release_count','sum'),veto_actions=('veto_count','sum'),changed_receipts=('changes','sum'),stopouts=('stopout','sum'));a.reset_index().to_csv(D/'daily_summary.csv',index=False)
b=x.groupby('kind').agg(scenarios=('net','size'),net_delta=('delta','sum'),gross_loss_delta=('loss_delta','sum'),negative=('neg','sum'),positive=('pos','sum'),no_trade=('no_trade','sum'),minimum_equity=('min_equity','min'),deadline_breaches=('late','sum'),release_actions=('release_count','sum'),veto_actions=('veto_count','sum'),changed_receipts=('changes','sum'),stopouts=('stopout','sum'));b.reset_index().to_csv(D/'matched_summary.csv',index=False);print(b.to_string())
# Compare original source grading on the exact matched nominal daily periods.
cols=['target_trades','target_gross_win','target_gross_loss','target_net','target_avg_win','target_avg_loss','target_net_per_trade'];p=pd.read_csv(D.parent/'plerci_release/source_grading.csv');p=p.query("period=='day' and latency==0")[["key"]+cols];p3=pd.read_csv(D.parent/'plerci_capital/source_grading.csv');print('March source fields',p3.columns.tolist());p3=p3.query("period=='day' and latency==0");p3=p3[p3.key.str.startswith('2026-03')][['key']+cols].drop_duplicates();p=pd.concat([p,p3]).drop_duplicates('key');y=x[x.latency==0].merge(p,on='key',how='left',validate='many_to_one');assert y.target_trades.notna().all();y['net_per_trade']=y.net/y.closed.replace(0,np.nan);forheads=['gross_win','gross_loss','net','avg_win','avg_loss','net_per_trade'];
for h in forheads:y[h+'_pass']=(y[h]>=y['target_'+h]-1e-8)&(y.closed>0)
y['all_six_pass']=y[[h+'_pass' for h in forheads]].all(axis=1);y.to_csv(D/'source_grading.csv',index=False);y.groupby('kind')[[h+'_pass' for h in forheads]+['all_six_pass']].sum().reset_index().to_csv(D/'source_grading_counts.csv',index=False)
# Stress branch evidence (never claim independent trades).
t=stress_data();s=t.groupby('start_reserve').agg(branches=('act','size'),parents=('first_id','nunique'),rescue=('rescue','sum'),harm=('harm','sum'),net_delta=('d_net','mean'),base_parent_cliff=('base_parent_cliff','sum'),alt_parent_cliff=('alt_parent_cliff','sum'));s.reset_index().to_csv(D/'stress_summary.csv',index=False)
