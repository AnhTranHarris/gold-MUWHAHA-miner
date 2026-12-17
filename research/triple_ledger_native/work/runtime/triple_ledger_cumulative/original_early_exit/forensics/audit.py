from pathlib import Path
import hashlib,zipfile,numpy as np,pandas as pd
from numba import njit
D=Path(__file__).resolve().parent;R=D.parent;RAW=Path('/tmp/whatif_raw');Z=R/'R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip';Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);TH=np.array([30,50,75,100,150,200,300]);TS=np.array([250,500,1000,2000,3000,5000,7000,10000,14000,20000,26500])
@njit
def scan(t,b,a,e,x,buy):
 n=len(e);v=np.empty((n,4),np.int64);h=np.full((n,len(TH),3),-999999,np.int64);p=np.full((n,len(TS),4),-999999,np.int64)
 for i in range(n):
  st=e[i];end=x[i];px=a[st] if buy[i] else b[st];lo=999999;hi=-999999;gap=0;last=t[st];k=0
  for j in range(st,end+1):
   net=(b[j]-px if buy[i] else px-a[j])-2;dt=t[j]-t[st];lo=min(lo,net);hi=max(hi,net);gap=max(gap,t[j]-last);last=t[j]
   for r in range(len(TH)):
    if j>st and h[i,r,0]==-999999 and net<=-TH[r]:h[i,r,0]=dt;h[i,r,1]=net;h[i,r,2]=-1
    elif h[i,r,0]!=-999999 and net>0 and h[i,r,2]<0:h[i,r,2]=dt-h[i,r,0]
   while k<len(TS) and dt>=TS[k]:
    if j<end:p[i,k,0]=net;p[i,k,1]=hi;p[i,k,2]=dt;p[i,k,3]=gap
    k+=1
  v[i,0]=lo;v[i,1]=hi;v[i,2]=gap;v[i,3]=net
 return v,h,p
@njit
def account(t,b,a,e,x,buy,group,ng):
 es=np.argsort(e);xs=np.argsort(x);ip=0;ix=0;n=len(e);nb=np.zeros(ng,np.int64);ns=nb.copy();eb=nb.copy();ep=nb.copy();bal=np.full(ng,10000,np.int64);peak=bal.copy();mine=bal.copy();dd=nb.copy();pct=np.zeros(ng);maxn=nb.copy();free=np.full(ng,10000.);ml=np.full(ng,np.inf);active=np.full(ng,-1,np.int64);slot=active.copy();na=0
 for j in range(len(t)):
  for step in range(2):
   if step==1:
    while ix<n and x[xs[ix]]==j:
     i=xs[ix];g=group[i];px=a[e[i]] if buy[i] else b[e[i]];bal[g]+=(b[j]-px if buy[i] else px-a[j])-2
     if buy[i]:nb[g]-=1;eb[g]-=px
     else:ns[g]-=1;ep[g]-=px
     if nb[g]+ns[g]==0:
      k=slot[g];na-=1;active[k]=active[na];slot[active[k]]=k;slot[g]=-1
     ix+=1
    while ip<n and e[es[ip]]==j:
     i=es[ip];g=group[i]
     if nb[g]+ns[g]==0:slot[g]=na;active[na]=g;na+=1
     if buy[i]:nb[g]+=1;eb[g]+=a[j]
     else:ns[g]+=1;ep[g]+=b[j]
     ip+=1
   for k in range(na):
    g=active[k];cnt=nb[g]+ns[g];eq=bal[g]+nb[g]*b[j]-eb[g]+ep[g]-ns[g]*a[j]-2*cnt;peak[g]=max(peak[g],eq);mine[g]=min(mine[g],eq);dd[g]=max(dd[g],peak[g]-eq);pct[g]=max(pct[g],(peak[g]-eq)/peak[g]*100);maxn[g]=max(maxn[g],cnt);margin=cnt*(a[j]+b[j])/100.;free[g]=min(free[g],eq-margin);ml[g]=min(ml[g],eq/margin*100)
 assert ip==n and ix==n and na==0
 return bal,mine,dd,pct,maxn,free,ml

def load():
 z=zipfile.ZipFile(Z);arr=[]
 for m in range(2,10):
  def read(s):return pd.read_csv(z.open(next(n for n in z.namelist() if f'months/2026-{m:02}/' in n and s in n and n.endswith('.csv'))))
  a=read('INDEPENDENT_OUTCOME_ORACLE').merge(read('ORACLE_INTRATRADE_PATH_METRICS'),on=['original_row','entry_quote_ordinal','exit_quote_ordinal'],validate='one_to_one').merge(read('ORACLE_STUDY_FLAGS')[['original_row','overlaps_any_other_mapped_trade','borrowed_time_outside_nonoverlap_partition']],on='original_row',validate='one_to_one');a['month']=m;a['net']=a.aligned_net_usd;a['hold']=(a.exit_time_msc-a.entry_time_msc)/1000;a['strict']=(a.hold<30)&(a.max_observed_quote_gap_milliseconds<=2000)&(a.exit_quote_ordinal>a.entry_quote_ordinal+1);arr.append(a)
 return pd.concat(arr,ignore_index=True)
def main():
 assert hashlib.file_digest(Z.open('rb'),'sha256').hexdigest()=='335717b740c1ab8684f7d4f73e638f4cd5ca8485587e7107336ec9d462683837';pins={Path(p).name:h for h,p in (s.split() for s in (R/'whatif_v3/RAW_QUOTES.sha256').read_text().splitlines())};X=load();assert len(X)==244372 and X.original_row.is_unique and round(X.net.sum()*100)==31917223;hh=[];pp=[];acc=[];qa=[]
 for m in range(2,10):
  d=X[X.month==m];f=RAW/f'month{m:02}.bin';assert hashlib.file_digest(f.open('rb'),'sha256').hexdigest()==pins[f.name];q=np.memmap(f,dtype=Q,mode='r');t,b,a=q['t'],q['b'],q['a'];e=d.entry_quote_ordinal.to_numpy('int64')-1;x=d.exit_quote_ordinal.to_numpy('int64')-1;buy=d.side.eq('BUY').to_numpy();cent=lambda v:np.rint(v*100).astype('int64');assert np.array_equal(t[e],d.entry_time_msc) and np.array_equal(t[x],d.exit_time_msc) and np.array_equal(b[e],cent(d.entry_bid_usd)) and np.array_equal(a[e],cent(d.entry_ask_usd)) and np.array_equal(b[x],cent(d.exit_bid_usd)) and np.array_equal(a[x],cent(d.exit_ask_usd));v,h,p=scan(t,b,a,e,x,buy);assert np.array_equal(v[:,0],cent(d.mae_net_usd)) and np.array_equal(v[:,1],cent(d.mfe_net_usd)) and np.array_equal(v[:,2],d.max_observed_quote_gap_milliseconds) and np.array_equal(v[:,3],cent(d.net)) and np.array_equal(v[:,3],cent(d.original_target_net_usd));hh.append(h);pp.append(p);qa.append(dict(month=m,quotes=len(q),verified_paths=len(d)))
  for scope,mask in ([] if (D/'hypothetical_account_exposure.csv').exists() else [('full',np.ones(len(d),bool)),('strict',d.strict.to_numpy())]):
   for period in ['day','month']:
    dates=pd.to_datetime(d.loc[mask,'entry_time_msc'],unit='ms').dt.strftime('%Y-%m-%d' if period=='day' else '%Y-%m');g,labels=pd.factorize(dates,sort=True);r=account(t,b,a,e[mask],x[mask],buy[mask],g,len(labels));assert (r[0].sum()-10000*len(labels))==cent(d.loc[mask,'net']).sum();acc.append(pd.DataFrame(dict(scope=scope,period=period,label=labels,final_balance_usd=r[0]/100,min_equity_usd=r[1]/100,max_dd_usd=r[2]/100,max_dd_pct=r[3],max_concurrent=r[4],min_free_margin_usd=r[5]/100,min_margin_level_pct=r[6])))
  print('verified',m,len(d),flush=True)
 H=np.concatenate(hh);P=np.concatenate(pp);pd.DataFrame(qa).to_csv(D/'verification.csv',index=False);
 if acc:pd.concat(acc).to_csv(D/'hypothetical_account_exposure.csv',index=False)
 rows=[];thr=[];pre=[];per=[]
 for sc,s in [('full',np.ones(len(X),bool)),('strict',X.strict.to_numpy())]:
  for m in [0,*range(2,10)]:
   base=s&((X.month==m).to_numpy() if m else True)
   for side in ['ALL','BUY','SELL']:
    for outcome,o in [('win',X.net.gt(0)),('loss',X.net.lt(0))]:
     A=X[base&o&((X.side==side) if side!='ALL' else True)];r=dict(scope=sc,month=m,side=side,outcome=outcome,trades=len(A),cash=A.net.sum(),positive_intratrade=int(A.mfe_net_usd.gt(0).sum()),overlap=int(A.overlaps_any_other_mapped_trade.sum()),loss_49_to_59c=int(A.net.between(-.59,-.49).sum()))
     for c in ['net','hold','original_hold_seconds','mae_net_usd','mfe_net_usd','entry_spread_usd','max_peak_to_current_drawdown_usd','quote_path_efficiency','quote_direction_turn_count']:
      for k in [.05,.25,.5,.75,.95,.99]:r[f'{c}_q{int(k*100)}']=A[c].quantile(k)
     for u in [1,3,5,10,15,20,25,30]:r[f'mapped_exit_by_{u}s']=int(A.hold.le(u).sum());r[f'booked_exit_by_{u}s']=int(A.original_hold_seconds.le(u).sum())
     rows.append(r)
   for i,th in enumerate(TH):
    eligible=base&(H[:,i,0]!=-999999);w=eligible&X.net.gt(0);l=eligible&X.net.lt(0);rec=eligible&(H[:,i,2]>=0);thr.append(dict(scope=sc,month=m,threshold_usd=-th/100,hit=int(eligible.sum()),winners=int(w.sum()),losers=int(l.sum()),recovered=int(rec.sum()),median_hit_s=np.median(H[eligible,i,0])/1000,median_recovery_s=np.median(H[rec,i,2])/1000,source_win_cash=X.net[w].sum(),source_loss_cash=X.net[l].sum(),immediate_mark_cash=H[eligible,i,1].sum()/100))
   for i,ms in enumerate(TS):
    eligible=base&(P[:,i,0]!=-999999)&(P[:,i,3]<=2000)&(P[:,i,2]<30000)
    for state,st in [('negative_never_positive',(P[:,i,0]<0)&(P[:,i,1]<=0)),('negative_previously_positive',(P[:,i,0]<0)&(P[:,i,1]>0)),('nonnegative',P[:,i,0]>=0)]:
     j=eligible&st;w=j&X.net.gt(0);l=j&X.net.lt(0);pre.append(dict(scope=sc,month=m,checkpoint_ms=ms,state=state,count=int(j.sum()),winners=int(w.sum()),losers=int(l.sum()),winner_cash=X.net[w].sum(),loser_cash=X.net[l].sum(),mark_median=np.median(P[j,i,0])/100 if j.any() else np.nan))
  pd.DataFrame(rows).to_csv(D/'source_distributions.csv',index=False);pd.DataFrame(thr).to_csv(D/'adverse_first_passage.csv',index=False);pd.DataFrame(pre).to_csv(D/'causal_prefix_cohorts.csv',index=False)
  for clock in ['original_exit_sec','exit_time_msc']:
   A=X[s].copy();A['t']=A[clock]*(1000 if clock=='original_exit_sec' else 1);dt=pd.to_datetime(A.t,unit='ms');A['day']=dt.dt.strftime('%Y-%m-%d');A['week']=(dt.dt.normalize()-pd.to_timedelta(dt.dt.weekday,unit='d')).dt.strftime('%Y-%m-%d');A['month']=dt.dt.strftime('%Y-%m');A['hour']=dt.dt.strftime('%Y-%m-%d %H:00')
   for period in ['month','week','day','hour']:
    for k,B in A.groupby(period):
     B=B.sort_values(['t','original_row']);v=B.net.to_numpy();t=B.t.to_numpy();c=np.r_[0,np.cumsum(v)];peak=np.maximum.accumulate(c);loss=np.minimum(v,0);cs=np.r_[0,np.cumsum(loss)];start=np.searchsorted(t,t-60000,side='left');runs=np.diff(np.r_[-1,np.flatnonzero(v>=0),len(v)])-1;per.append(dict(scope=sc,clock=clock,period=period,label=k,trades=len(v),wins=int((v>0).sum()),losses=int((v<0).sum()),gross_win=np.maximum(v,0).sum(),gross_loss=loss.sum(),net=v.sum(),min_cash_from_100=100+c.min(),max_realized_dd=(peak-c).max(),max_consecutive_losses=runs.max(),worst_60s_gross_loss=(cs[1:]-cs[start]).min()))
 pd.DataFrame(rows).to_csv(D/'source_distributions.csv',index=False);pd.DataFrame(thr).to_csv(D/'adverse_first_passage.csv',index=False);pd.DataFrame(pre).to_csv(D/'causal_prefix_cohorts.csv',index=False);pd.DataFrame(per).to_csv(D/'period_loss_clustering.csv',index=False);print('COMPLETE',len(X),flush=True)
if __name__=='__main__':main()
