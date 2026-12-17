"""Grade complete native receipts, never archived substitutes. All amounts are USD in report tables."""
from pathlib import Path
import ctypes as C,hashlib,json,numpy as np,pandas as pd
D=Path(__file__).resolve().parent;RAW=Path('/tmp/hg_entryfix/raw');Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);P=C.c_void_p;I=C.c_int
lib=C.CDLL(str(D/'path_diagnostics.so'));lib.paths.argtypes=[P,I,P,P,P,I,I,P];lib.paths.restype=None
ptr=lambda x:x.ctypes.data
monthly=[];days=[];coh=[];checks=[]
for path in sorted(D.glob('*.json')):
 try:r=json.loads(path.read_text())
 except:continue
 if 'scenario' not in r or 'tested_entries' not in r:continue
 m=r['month'];lev=r['leverage'];cap=r['initial_capital'];lat=r['latency_ms'];sc=r['scenario'];mode=r['direction_mode'];key=dict(month=m,leverage=lev,capital=cap,latency_ms=lat,scenario=sc,direction=mode)
 with np.load(path.with_suffix('.npz')) as z:f=z['f'];s=z['s'];o=z['o'];st=z['state'];dg=z['diag']
 q=np.memmap(RAW/f'month{m:02}.bin',Q,'r');u=o[:,14]>0
 if u.any() and o[u,1].max()>=len(q):q=np.concatenate([q,np.memmap(RAW/f'month{m+1:02}.bin',Q,'r')[:1]])
 ff=f[u];jj=o[u,1];ss=s[u];v=o[u,5];rt=o[u,3];rq=o[u,2];age=q['t'][jj]-q['t'][ff]
 assert len(f)==r['tested_entries'] and u.sum()==r['closed'] and (jj>ff).all() and np.array_equal(v,np.where(ss,q['b'][ff]-q['a'][jj]-2,q['b'][jj]-q['a'][ff]-2))
 if lat>=0:delay=np.full(len(ff),lat,'i8')
 else:
  with np.errstate(over='ignore'):
   x=q['t'][ff].astype('u8')+ff.astype('u8')*np.uint64(0x9e3779b97f4a7c15)+ss.astype('u8');x=(x^(x>>np.uint64(30)))*np.uint64(0xbf58476d1ce4e5b9);x=(x^(x>>np.uint64(27)))*np.uint64(0x94d049bb133111eb);x^=x>>np.uint64(31);delay=np.array([0,250,1000,2000],dtype='i8')[x&3]
 assert (q['t'][jj]>=rt+delay).all();assert (jj[rq>=0]>rq[rq>=0]).all();assert (q['t'][jj[rq<0]]>rt[rq<0]).all();prev=jj-1;assert np.all((prev<=rq)|(q['t'][prev]<rt+delay)|((rq<0)&(q['t'][prev]<=rt)))
 assert np.array_equal(o[u,7],age>=30000);assert v.sum()==r['net_cents'];assert round(st[0]-r['start_balance']*100)==v.sum();assert (o[:,0]>0).all();assert (u.sum()+sum((o[:,0]==k).sum() for k in [2,3,4])+int(dg[18]))==len(f)
 row=dict(**key,scheduled=len(f),closed=int(u.sum()),wins=int((v>0).sum()),losses=int((v<0).sum()),breakeven=int((v==0).sum()),net=v.sum()/100,gross_win=v[v>0].sum()/100,gross_loss=-v[v<0].sum()/100,commission=.02*len(v),min_equity=st[2]/100,ending_balance=st[0]/100,start_balance=r['start_balance'],max_dd_pct=st[4],margin_denied=int((o[:,0]==3).sum()),capacity_denied=int((o[:,0]==2).sum()),risk_denied=int((o[:,0]==4).sum()),stopouts=int(o[:,10].sum()),late=int(o[u,7].sum()),gaps=int(o[u,6].sum()),overnight_source_clock=int((q['t'][jj]//86400000!=q['t'][ff]//86400000).sum()),unresolved=int(dg[18]),hft07_commits=int(o[:,8].sum()),hft09_select=int((o[:,9]>0).sum()),hft09_actual=int(dg[5]),hft09_corrective=int(dg[6]),early_exits=int(dg[19]),max_age_ms=int(age.max(initial=0)))
 for k,val in zip(['hft07_actual','hft07_corrective','hft07_actual_reads','hft07_corrective_reads','hft07_decision_evals','hft07_actual_effect','hft07_corrective_effect','hft07_fixed_mismatch'],r['holding_feedback']):row[k]=val
 monthly.append(row);checks.append(dict(**key,verified_settlements=int(u.sum()),sha256=hashlib.sha256(o.tobytes()).hexdigest(),file=path.with_suffix('.npz').name))
 if sc=='fresh' and lat==0:
  dates=pd.to_datetime(q['t'][f],unit='ms').strftime('%Y-%m-%d');c=o[:,5];df=pd.DataFrame(dict(day=dates,scheduled=1,closed=u,wins=u&(c>0),losses=u&(c<0),net=np.where(u,c,0)/100,gross_win=np.where(u&(c>0),c,0)/100,gross_loss=np.where(u&(c<0),-c,0)/100,margin_denied=o[:,0]==3,late=o[:,7]>0));day=df.groupby('day').sum().reset_index().assign(**key);days.append(day)
  h=np.full((len(f),10),-2147483648,'i8');lib.paths(ptr(q),len(q),ptr(f),ptr(s),ptr(o),len(f),lat,ptr(h));loss=u&(c<0);gap=o[:,6]>0;early=o[:,15]==1
  for nm,mask in [('quote_gap',gap),('early_exit_no_gap',~gap&early),('no_gap_no_early_exit',~gap&~early)]:
   for sd in (0,1):
    x=loss&mask&(s==sd);coh.append(dict(**key,cohort=nm,side='SELL' if sd else 'BUY',losses=int(x.sum()),gross_loss=-c[x].sum()/100,positive_before_loss=int((x&(h[:,2]>0)).sum()),loss_after_positive=-c[x&(h[:,2]>0)].sum()/100,positive_before_request=int((x&(h[:,8]>0)).sum()),loss_after_positive_before_request=-c[x&(h[:,8]>0)].sum()/100))
 print('GRADED',path.name,len(v),flush=True)
if monthly:
 df=pd.DataFrame(monthly).sort_values(['direction','scenario','leverage','capital','latency_ms','month']);df['win_rate']=100*df.wins/df.closed.replace(0,np.nan);df['profit_factor']=df.gross_win/df.gross_loss.replace(0,np.nan);df['net_per_trade']=df.net/df.closed.replace(0,np.nan);df.to_csv(D/'clean_monthly.csv',index=False)
 sums=['scheduled','closed','wins','losses','breakeven','net','gross_win','gross_loss','commission','margin_denied','capacity_denied','risk_denied','stopouts','late','gaps','overnight_source_clock','unresolved','hft07_commits','hft09_select','hft09_actual','hft09_corrective','early_exits','hft07_actual','hft07_corrective','hft07_actual_effect','hft07_corrective_effect'];g=df.groupby(['direction','scenario','leverage','capital','latency_ms']);out=g[sums].sum();out['months']=g.month.nunique();out['min_equity']=g.min_equity.min();out['max_dd_pct']=g.max_dd_pct.max();out['ending_balance_last_month']=g.ending_balance.last();out['win_rate']=100*out.wins/out.closed.replace(0,np.nan);out['profit_factor']=out.gross_win/out.gross_loss.replace(0,np.nan);out['net_per_trade']=out.net/out.closed.replace(0,np.nan);out.reset_index().to_csv(D/'clean_aggregate.csv',index=False)
 if days:pd.concat(days,ignore_index=True).to_csv(D/'clean_daily.csv',index=False)
 if coh:pd.DataFrame(coh).to_csv(D/'clean_protection_cohorts.csv',index=False)
 pd.DataFrame(checks).to_csv(D/'receipt_verification.csv',index=False)
 print(out[['months','scheduled','closed','net','gross_loss','min_equity','max_dd_pct','late']].to_string())
