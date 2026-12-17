from study import *
import transport

def py_summary(idx,dist,g,days,y,res=None):
 seen=set();d={};last=0
 for j,dd in zip(idx,dist):
  if int(g[j]) in seen:continue
  seen.add(int(g[j]));v=y[j].copy()
  if res is not None:
   a,b=res+v[0],res+v[1];r=float(a<0 and b>=0);h=float(a>=0 and b<0);v=np.array([r,h,v[2],b-a,v[3],v[4],v[5],v[6],v[7],r-h])
  w=1/(1+dd*dd);d.setdefault(int(days[j]),[]).append((w,v));last=dd
  if len(seen)>=32:break
 vals=np.array([np.average([v for w,v in q],axis=0,weights=[w for w,v in q]) for q in d.values()]);return np.r_[vals.mean(axis=0),vals.std(axis=0,ddof=1)/np.sqrt(len(vals)) if len(vals)>1 else np.full(10,np.inf),len(seen),len(d),last]

def check_native():
 rows=[]
 for m in (3,4,5):
  test=load(A/f'enriched_{m:02}.csv');tr=pd.concat([load(A/f'enriched_{j:02}.csv') for j in range(2,m)]+[load(A/'stress_enriched.csv')]);cut=int(pd.Timestamp(f'2026-{m:02}-01',tz='UTC').timestamp()*1000);tr=tr[tr.maturity<cut];assert tr.maturity.max()<cut
  for act in (1,2):
   for side in (0,1):
    a=tr[(tr.act==act)&(tr.x0==side)];t=test[(test.act==act)&(test.x0==side)]
    if len(a)<16 or not len(t):continue
    t=t.iloc[np.linspace(0,len(t)-1,min(8,len(t)),dtype=int)]
    for cls,v in [(Analog,'capital'),(Analog,'structure'),(transport.Transport,'transport'),(transport.Transport,'transport_local')]:
     mod=cls(a,v);p=mod.predict(t);X=(t[mod.cols].to_numpy()-mod.c)/mod.s;dd,ii=mod.tree.query(X,k=min(256,mod.n));dd/=np.sqrt(len(mod.cols));r=np.array([py_summary(j,d,mod.g,mod.d,mod.Y,float(x) if cls is transport.Transport else None) for j,d,x in zip(ii,dd,t.x7)]);assert np.allclose(p,r,atol=1e-10,rtol=1e-10,equal_nan=True);rows.append(dict(month=m,action=act,side=side,view=v,queries=len(t),values=p.size,status='PASS',latest_maturity=int(tr.maturity.max()),cutoff=cut))
 pd.DataFrame(rows).to_csv(D/'native_verification.csv',index=False)

def stress_invariance():
 a=load(A/'stress_enriched.csv');keys=['month','first_id','ord','latency','act'];g=a.groupby(keys);vary=g.start_reserve.nunique()>1;rows=[]
 for c in ['base_parent_reserve','alt_parent_reserve','base_parent_cash','alt_parent_cash']:
  a['residual']=a[c]-a.x7 if 'reserve' in c else a[c];v=a.groupby(keys).residual.agg(['min','max']);r=(v['max']-v['min'])[vary];rows.append(dict(outcome=c,matched_groups=len(r),within_one_cent=int((r<=.0100001).sum()),median_range=r.median(),p95_range=r.quantile(.95),max_range=r.max()))
 pd.DataFrame(rows).to_csv(D/'reserve_invariance.csv',index=False)

def source_comparison():
 # Validate saved terminal outcome and maturity against immutable original source IDs.
 zpath=next(P.glob('R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED*.zip'));z=zipfile.ZipFile(zpath);rows=[];checks=[]
 for m in (2,3,4,5):
  s=pd.read_csv(A/f'source_{m:02}.csv');n=next(n for n in z.namelist() if f'2026-{m:02}/' in n and 'INDEPENDENT_OUTCOME_ORACLE' in n and n.endswith('.csv'));raw=pd.read_csv(z.open(n),usecols=['original_row','aligned_net_usd','exit_time_msc']);raw=raw.rename(columns={'original_row':'id'});v=s.merge(raw,on='id',validate='many_to_one');assert len(v)==len(s) and np.allclose(v.net,v.aligned_net_usd,rtol=0,atol=1e-8) and np.array_equal(v.maturity,v.exit_time_msc);checks.append(dict(month=m,rows=len(s),parents=s.id.nunique(),sha256=sha(A/f'source_{m:02}.csv'),status='terminal outcomes and maturity match original; causal feature values inherited'))
  h=load(A/f'enriched_{m:02}.csv')
  for typ,a,g,c in [('source',s,'id','continuation_gain'),('branch_baseline',h,'first_id','baseline_gain')]:
   a=a.copy();a['baseline_gain']=a.base_parent_cash-a.x2 if typ=='branch_baseline' else np.nan;sign=np.sign(a[['x45','x50','x55']].to_numpy());a['regime']=np.where((sign>0).all(axis=1),'all_favorable',np.where((sign<0).all(axis=1),'all_adverse','mixed_or_flat'));a['role']=np.where(a.x3>0,'previous_profit','never_positive');a['recover']=(a[c]>.25);a['weight']=1/a.groupby(g)[g].transform('size')
   for (reg,role),d in a.groupby(['regime','role']):rows.append(dict(month=m,source=typ,regime=reg,role=role,observations=len(d),parents=d[g].nunique(),recovery_row_mean=d.recover.mean(),recovery_parent_weighted=np.average(d.recover,weights=d.weight)))
 pd.DataFrame(checks).to_csv(D/'source_verification.csv',index=False);pd.DataFrame(rows).to_csv(D/'source_regime_comparison.csv',index=False)

def summary():
 r=pd.concat([pd.read_csv(p) for p in sorted(D.glob('episode_results_*.csv'))]+[pd.read_csv(p) for p in sorted(D.glob('transport_results_*.csv'))]);r.to_csv(D/'all_episode_results.csv',index=False);r.groupby('kind')[['contexts','episodes','selected_episodes','paired_net','gross_loss_delta','negative_base','negative_after','rescue','harm','deadline_delta']].sum().reset_index().to_csv(D/'summary.csv',index=False)
 f=pd.concat([pd.read_csv(p) for p in sorted(D.glob('transport_forecast_*.csv'))]);f['weighted']=f.n*f.brier;f['ref_weighted']=f.n*f.empirical_brier;g=f.groupby(['kind','head'])[['n','weighted','ref_weighted']].sum();g['brier']=g.weighted/g.n;g['empirical_brier']=g.ref_weighted/g.n;g.to_csv(D/'transport_forecast_summary.csv')
 # Keep underlying parent regime features and exact compact support labels for later reproduction, no raw quote copies.
 keep=set(['month','start','latency','first_id','ord','ms','maturity','act','base_parent_cliff','alt_parent_cliff','d_net','d_parent_reserve','d_min_equity','d_late','d_negative','alt_terminal_reserve','base_terminal_reserve','d_chain_deficit','base_net','base_negative','d_gross_loss','base_min_equity','alt_min_equity','base_parent_reserve','alt_parent_reserve','base_parent_cash','alt_parent_cash','start_reserve','start_capital'])
 keep.update(f'x{i}' for ids in VIEWS.values() for i in ids);keep.add('x0');sd=D/'support_inputs';sd.mkdir(exist_ok=True)
 for p in [A/f'enriched_{m:02}.csv' for m in (2,3,4,5)]+[A/'stress_enriched.csv']:
  a=pd.read_csv(p,usecols=lambda x:x in keep);a.to_csv(sd/(p.stem+'.csv.gz'),index=False,compression='gzip')
if __name__=='__main__':
 check_native();stress_invariance();source_comparison();summary()
