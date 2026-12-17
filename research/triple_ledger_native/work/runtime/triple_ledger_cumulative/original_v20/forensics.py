from research import *
rows=[];stress=[]
for m in range(1,10):
 r,p,q=load(m);v=r['valid']>0;y=r['y'];n=len(r)
 for pref in ('','pass_'):
  z=np.load(O/f'{pref}decisions{m}.npz');keys=[k[:-2] for k in z.files if k.endswith('_i')]
  for key in keys:
   mode,name=key.split('_',1);mode=int(mode);i=z[key+'_i'];s=z[key+'_s'];k=z[key+'_k'];par=p[:,mode];
   if np.any(k!=0):continue
   # Exact selected-side and counterfactual values from the pinned oracle rows.
   if np.array_equal(i,np.flatnonzero(par>=0)):
    for dst in range(2):
     j=i[(s==dst)&(par[i]!=s)&v[i]];a=y[j,dst];b=y[j,1-dst];rows.append(dict(month=m,schedule=mode,model=name,destination='BUY' if dst==0 else 'SELL',flips=len(j),rescued=int(((a>0)&(b<=0)).sum()),damaged=int(((a<=0)&(b>0)).sum()),cash_delta=int((a.astype('i8')-b).sum()),both_profitable_better=int(((a>0)&(b>0)&(a>b)).sum()),both_profitable_worse=int(((a>0)&(b>0)&(a<b)).sum())))
   if pref=='' and name in ('parent','R129_hazard','R130_liquidity','R131_joint','R134_quality','R134_volume'):
    val=y[i,s];good=v[i];
    for cost in (0,10,20):
     g=val[good]-cost;stress.append(dict(month=m,schedule=mode,model=name,extra_cost_cents=cost,trades=len(i),wins=int((g>0).sum()),net_cents=int(g.sum(dtype='i8'))))
a=pd.DataFrame(rows);a.to_csv(O/'correction_monthly.csv',index=False);b=a.groupby(['schedule','model','destination']).sum(numeric_only=True).reset_index();b.to_csv(O/'correction_all.csv',index=False);c=pd.DataFrame(stress);c.to_csv(O/'stress_monthly.csv',index=False);e=c.groupby(['schedule','model','extra_cost_cents']).sum(numeric_only=True).reset_index();e['accuracy']=e.wins/e.trades*100;e['net']=e.net_cents/100;e.to_csv(O/'stress_all.csv',index=False);print(b[(b.schedule==1)&(b.model=='R131_joint')].to_string(index=False));print(e[(e.schedule==1)&e.model.isin(['parent','R131_joint'])].to_string(index=False))
