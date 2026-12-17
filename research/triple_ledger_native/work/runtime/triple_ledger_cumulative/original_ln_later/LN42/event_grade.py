from hold_research import *
O=np.dtype([('ord','<i8'),('age','<i8'),('requested','<i8'),('mark','<i4'),('mae','<i4'),('status','<i4')]);rows=[];qa=[];rng=np.random.default_rng(42)
for m in range(1,10):
 k,y,a,q=read(m);subprocess.run([str(W/'event_replay'),str(U/f'month{m:02}.bin'),str(W/f'key{m:02}.bin'),str(W/'event.bin')],check=True);v=np.fromfile(W/'event.bin',O).reshape(-1,4);assert len(v)==len(k);good=y['valid']==1;assert (v[good]['status']==1).all() and (v['age'][v['status']==1]<=30000).all()
 for mode in range(4):
  vv=v[:,mode];g=vv['status']==1;fi=k['ord'][g];ex=vv['ord'][g];s=k['side'][g];assert (ex>fi).all() and np.array_equal(q['t'][ex]-q['t'][fi],vv['age'][g]) and np.array_equal(np.where(s==1,q['b'][ex]-q['a'][fi],q['b'][fi]-q['a'][ex]),vv['mark'][g]);
  for j in rng.choice(np.flatnonzero(good),100,replace=False):
   i=k['ord'][j];e=vv['ord'][j];p=q[i+1:e+1];r=p['b']-q['a'][i] if k['side'][j]==1 else q['b'][i]-p['a'];assert vv['mae'][j]==min(int(q['b'][i]-q['a'][i]),int(r.min()))
  qa.append(dict(month=m,mode=mode,unique=len(k),eligible_exact=int(good.sum()),timely=int(g.sum()),deadline_gap=int((vv['status']==-1).sum()),end_missing=int((vv['status']==0).sum()),scalar_checks=100))
  for name in NAMES:
   j=a[name];t=a[name+'_t'];fill=q['t'][k['ord'][j]];valid=good[j]&(fill-t<=2000);emb=(t%DAY>=120000)&(fill%DAY<DAY-32000);z=y[j];p=vv[j]
   for block,b in [('all',np.ones(len(j),bool)),('cal',emb&(t//DAY%5==0)),('diag',emb&(t//DAY%5==1))]:
    g=valid&b;best=z['best'][g];x=p['mark'][g];r=best-x;assert (r>=0).all();bad=best<=0;win=best>0;rows.append(dict(month=m,source=name,block=block,mode=mode,eligible=len(x),entries=int(b.sum()),sum_exit=int(x.sum()),sum_oracle=int(best.sum()),sum_regret=int(r.sum()),sum_age=int(p['age'][g].sum()),sum_mae=int(p['mae'][g].sum()),positive=int((x>0).sum()),loss100=int((x<=-100).sum()),loss200=int((x<=-200).sum()),oracle_nonpositive=int(bad.sum()),sum_regret_nonpositive=int(r[bad].sum()),sum_exit_nonpositive=int(x[bad].sum()),sum_oracle_nonpositive=int(best[bad].sum()),sum_exit_oracle_positive=int(x[win].sum()),sum_oracle_positive=int(best[win].sum())))
  if mode==0:
   j=a['LN41'];w=vv[j];pd.DataFrame(dict(entry_ordinal=k['ord'][j],side=k['side'][j],exit_ordinal=w['ord'],exit_age_ms=w['age'],close_request_ms=w['requested'],exit_cents=w['mark'],status=w['status'],oracle_exit_ordinal=y['best_ord'][j],oracle_best_cents=y['best'][j])).to_csv(R/f'event_fixed_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':3})
 print(m,flush=True)
df=pd.DataFrame(rows);df.to_csv(R/'event_monthly.csv',index=False);g=df.groupby(['source','block','mode']).sum(numeric_only=True);n=g.eligible
for k in ['exit','oracle','regret','mae']:g['mean_'+k]=g['sum_'+k]/n/100
for k in ['positive','loss100','loss200']:g[k+'_pct']=100*g[k]/n
g['mean_age_s']=g.sum_age/n/1000;g['mean_regret_nonpositive']=g.sum_regret_nonpositive/g.oracle_nonpositive/100;g['aggregate_capture_positive']=g.sum_exit_oracle_positive/g.sum_oracle_positive;g.to_csv(R/'event_summary.csv');pd.DataFrame(qa).to_csv(R/'event_qa.csv',index=False);print(g.loc[('LN41',slice(None),slice(None)),['mean_exit','mean_mae','mean_regret_nonpositive','loss200_pct','mean_age_s']].to_string(),flush=True)
