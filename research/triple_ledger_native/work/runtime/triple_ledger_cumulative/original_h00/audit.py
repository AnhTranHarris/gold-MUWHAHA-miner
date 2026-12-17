import os,sys,hashlib,json,zipfile,subprocess,glob,tempfile
from pathlib import Path
import pandas as pd,numpy as np
D=Path(__file__).resolve().parent; BASE=Path(os.environ.get('HG_BASE','/mnt/data')); RAW=Path(os.environ.get('HG_RAW','/tmp/aovl16/raw')); FREEZE=BASE/'HybridGate_ENTRY_FREEZE_V21_20261128';sys.path.insert(0,str(FREEZE));from load_entries import load_entries
NA=np.iinfo(np.int32).min
names='record_net record_mfe record_mae record_dd record_peak_ms record_first_ms record_prepositive_mae record_giveback record_peak_to_exit_ms record_gap record_cross record_reloss record_turn record_hold_ms record_initial record_ticks strict peak30 mae30 first30 peak_ms30 prepositive_mae30 dd30 peak15 mark15 mark30 mark5 mark10 mark20 cross30 reloss30 pos_ticks30 ticks30 peak_ms15 first5 first15 timer28 extra_after_record_exit30 record_exit_age30 spread'.split()+['stop30','stop50','stop100','stop200','target20','target50','target100','target150','trail20_10','trail50_25','trail100_50','trail200_100','negative5','negative10','negative15','timer15','breakeven_after_profit','first_positive','trail50_25_dup','trail100_50_dup']
assert len(names)==60
qdt=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);qa=[];frames=[];control=[]
def cents(x):return np.rint(np.asarray(x)*100).astype(np.int64)
def get(z,m,suffix):return next(n for n in z.namelist() if n.endswith(suffix) and (m==1 or f'months/2026-{m:02}/' in n))
def scan(qfile,f,e,s):
 with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
  inp=Path(tmp)/'in';out=Path(tmp)/'out';np.column_stack([f,e,s]).astype('<i4').tofile(inp);subprocess.run(['/tmp/h00_scan',str(qfile),str(inp),str(out)],check=True);x=np.fromfile(out,dtype='<i4').reshape(-1,len(names));assert len(x)==len(f);return pd.DataFrame(x,columns=names)
for m in range(1,10):
 z=zipfile.ZipFile(next(BASE.glob('R9_JAN_COINEXX_HYPOTHETICAL*zip' if m==1 else 'R9_FEB_SEP_COINEXX*zip')));a=pd.read_csv(z.open(get(z,m,'INDEPENDENT_OUTCOME_ORACLE_V1.csv')));b=pd.read_csv(z.open(get(z,m,'ORACLE_INTRATRADE_PATH_METRICS_V1.csv')));c=pd.read_csv(z.open(get(z,m,'ORACLE_STUDY_FLAGS_V1.csv')));assert np.array_equal(a.original_row,b.original_row) and np.array_equal(a.original_row,c.original_row)
 f=a.entry_quote_ordinal.to_numpy()-1;e=a.exit_quote_ordinal.to_numpy()-1;s=(a.side=='SELL').astype(int).to_numpy();qfile=RAW/f'month{m:02}.bin';q=np.memmap(qfile,dtype=qdt,mode='r');assert (e>f).all();
 for k,idx in [('entry',f),('exit',e)]:
  assert np.array_equal(q['t'][idx],a[k+'_time_msc'])
  for side in ['bid','ask']:assert np.array_equal(q['b' if side=='bid' else 'a'][idx],cents(a[k+'_'+side+'_usd']))
 x=scan(qfile,f,e,s);assert np.array_equal(x.record_net,cents(a.aligned_net_usd));assert np.array_equal(x.record_net,cents(a.original_target_net_usd));
 for k,src in [('record_mfe','mfe_net_usd'),('record_mae','mae_net_usd'),('record_dd','max_peak_to_current_drawdown_usd'),('record_hold_ms','observed_hold_milliseconds'),('record_gap','max_observed_quote_gap_milliseconds')]:
  y=cents(b[src]) if src.endswith('usd') else b[src].to_numpy()
  if k=='record_hold_ms':
   dif=x[k].to_numpy()-y;hold_diff_count=int(np.count_nonzero(dif));hold_diff_max=int(np.max(np.abs(dif)));assert hold_diff_max<=5,(m,hold_diff_max)
  else:assert np.array_equal(x[k],y),(m,k,int(np.sum(x[k]!=y)))
 x['month']=m;x['id']=a.original_row;x['side']=a.side;x['leg']=a.leg;x['cycle_legs']=a.cycle_legs;x['cycle_net']=cents(a.cycle_target_net_usd);x['orig_hold']=a.original_hold_seconds;x['overlap']=c.overlaps_any_other_mapped_trade;x['borrow']=c.borrowed_time_outside_nonoverlap_partition;x['win']=x.record_net>0;x['hour']=pd.to_datetime(a.entry_time_msc,unit='ms',utc=True).dt.hour//8;x['entry_shift']=a.entry_shift_seconds;x['exit_shift']=a.exit_shift_seconds;x['source']='ledger';x['within']=a.within_original_partition;x['stage']=a.alignment_search_stage
 # prior 30s price direction and activity, causal from quote up to entry, not usable for choosing retrospectively selected entry
 ix=np.searchsorted(q['t'],q['t'][f]-30000,side='left');x['pre_move']=((q['b'][f].astype('int64')+q['a'][f]-q['b'][ix]-q['a'][ix])//2)*np.where(s==0,1,-1);x['pre_ticks']=f-ix;x['pre_valid']=(q['t'][f]-q['t'][ix]>=28000)
 # strict recorded cohort: source path itself, no quote gap; no overlap/borrow/wide spread flags separately
 x['record_clean']=(x.record_gap<=2000)&(x.record_hold_ms<=30000)&(x.overlap==0)&(x.borrow==0)
 frames.append(x);rr=load_entries(m,'R99 broad');ff=rr['fill_ordinal'];ss=rr['side'];assert np.array_equal(q['t'][ff],rr['fill_ms']);assert np.array_equal(q['b'][ff],rr['fill_bid_cents']);assert np.array_equal(q['a'][ff],rr['fill_ask_cents']);y=scan(qfile,ff,np.full(len(ff),-1),ss);y['month']=m;y['side']=np.where(ss==0,'BUY','SELL');y['hour']=pd.to_datetime(rr['fill_ms'],unit='ms',utc=True).hour//8;y['source']='R99';ix=np.searchsorted(q['t'],q['t'][ff]-30000,side='left');y['pre_move']=((q['b'][ff].astype('int64')+q['a'][ff]-q['b'][ix]-q['a'][ix])//2)*np.where(ss==0,1,-1);y['pre_ticks']=ff-ix;y['pre_valid']=(q['t'][ff]-q['t'][ix]>=28000);control.append(y)
 # independent scalar sampled full path, including exact endpoint check, strict 30s, peaks, first-positive and trailing next-quote result
 rng=np.random.default_rng(20261128+m);count=0
 for df,F,E,S in [(x,f,e,s),(y,ff,np.full(len(ff),-1),ss)]:
  for i in rng.choice(len(F),min(120,len(F)),replace=False):
   u=int(F[i]);v=int(E[i]);side=int(S[i]);end=np.searchsorted(q['t'],q['t'][u]+30000,side='right');valid=end<len(q) and end>u+1 and np.max(np.diff(q['t'][u:end+1]))<=2000;assert int(valid)==df.strict.iloc[i];count+=1
   if v>u:
    p=(q['b'][u]-q['a'][u:v+1]-2 if side else q['b'][u:v+1]-q['a'][u]-2);assert p[-1]==df.record_net.iloc[i] and p.max()==df.record_mfe.iloc[i] and p.min()==df.record_mae.iloc[i];count+=3
   if valid:
    p=(q['b'][u]-q['a'][u+1:end]-2 if side else q['b'][u+1:end]-q['a'][u]-2);assert p.max()==df.peak30.iloc[i];first=np.flatnonzero(p>0);assert (int(q['t'][u+1+first[0]]-q['t'][u]) if len(first) else -1)==df.first30.iloc[i];count+=2
 qa.append(dict(month=m,ledger=len(x),r99=len(y),endpoint_fields=6*len(x)+3*len(y),exact_excursion_and_gap_checks=4*len(x),duration_tolerance_checks=len(x),exact_cash_checks=2*len(x),hold_rounding_differences=hold_diff_count,hold_rounding_max_ms=hold_diff_max,scalar_checks=count,raw_sha256=hashlib.file_digest(open(qfile,'rb'),'sha256').hexdigest()))
 print(m,len(x),len(y),flush=True)
# aggregate without saving bulky rows
L=pd.concat(frames,ignore_index=True);R=pd.concat(control,ignore_index=True);assert L.id.nunique()==len(L)==272352;assert len(R)==613538
pd.DataFrame(qa).to_csv(D/'qa.csv',index=False)
def record(g):
 w=g[g.win];l=g[~g.win];n=len(g);d={'n':n,'wins':len(w),'net_usd':g.record_net.sum()/100,'median_hold_s':g.record_hold_ms.median()/1000,'median_original_hold_s':g.orig_hold.median(),'over30':int((g.record_hold_ms>30000).sum()),'gap2':int((g.record_gap>2000).sum()),'overlap':int(g.overlap.sum()),'borrow':int(g.borrow.sum()),'clean':int(g.record_clean.sum()),'wide_spread25':int((g.spread>25).sum()),'median_mfe':g.record_mfe.median()/100,'median_mae':g.record_mae.median()/100,'median_giveback':g.record_giveback.median()/100,'mfe_sum_usd':g.record_mfe.sum()/100,'winner_mfe_sum':w.record_mfe.sum()/100,'winner_net':w.record_net.sum()/100,'win_median_mae':w.record_mae.median()/100,'win_median_hold':w.record_hold_ms.median()/1000,'win_median_peak':w.record_peak_ms.median()/1000,'win_median_first':w.record_first_ms.median()/1000,'winner_reloss':int((w.record_reloss>0).sum()),'winner_peak_after15':int((w.record_peak_ms>15000).sum()),'winner_first_after15':int((w.record_first_ms>15000).sum()),'loss_ever_positive':int((l.record_mfe>0).sum()),'loss_positive_sum':l.loc[l.record_mfe>0,'record_mfe'].sum()/100,'win_giveback_sum':w.record_giveback.sum()/100,'win_giveback_25':int((w.record_giveback>=25).sum()),'win_giveback_50':int((w.record_giveback>=50).sum()),'win_peak_at_exit':int((w.record_giveback==0).sum()),'loss_median_mae':l.record_mae.median()/100,'loss_median_hold':l.record_hold_ms.median()/1000}
 for t in [30,50,100,200,500]:d[f'win_mae_ge{t}']=int((w.record_mae<=-t).sum());d[f'win_prepos_mae_ge{t}']=int((w.record_prepositive_mae<=-t).sum())
 return d
def path(g):
 v=g[g.strict==1];w=v[v.peak30>0];l=v[v.peak30<=0];d={'n':len(g),'strict':len(v),'wins30':len(w),'oracle30':v.peak30.sum()/100,'median_peak':w.peak30.median()/100,'median_first_s':w.first30.median()/1000,'median_peak_s':w.peak_ms30.median()/1000,'median_mae':v.mae30.median()/100,'median_win_mae':w.mae30.median()/100,'winner_peak_after15':int((w.peak_ms30>15000).sum()),'first_after15':int((w.first30>15000).sum()),'early_profit_then_reloss':int(((w.first30<=15000)&(w.mark15<=0)).sum()),'unprofitable_paths':len(l),'unprofitable_mae_med':l.mae30.median()/100,'win_reloss':int((w.reloss30>0).sum())}
 for h in [5,10,15,20,30]:
  if h==30: mark=v.mark30
  else:mark=v[f'mark{h}']
  d[f'mark{h}_positive']=int((mark>0).sum());d[f'mark{h}_net']=mark[mark!=NA].sum()/100;d[f'negative{h}_then_win']=int(((mark<=0)&(mark!=NA)&(v.first30>h*1000)).sum());d[f'negative{h}_recover']=int(((mark<=0)&(mark!=NA)&(v.peak30>0)&((v.first30>h*1000))).sum())
 for t in [30,50,100,200,500]:d[f'win_prepos_mae_ge{t}']=int((w.prepositive_mae30<=-t).sum());d[f'win_mae_ge{t}']=int((w.mae30<=-t).sum())
 return d
def groups(df,fn,source):
 out=[dict(source=source,dimension='all',key='all',**fn(df))]
 for dim in ['month','side','hour','pre_move_band','spread_band']+(['leg','record_clean','hold_band','stage'] if source=='ledger' and fn==record else []):
  for k,g in df.groupby(dim,observed=True):out.append(dict(source=source,dimension=dim,key=str(k),**fn(g)))
 for (m,s),g in df.groupby(['month','side']):out.append(dict(source=source,dimension='month_side',key=f'{m}:{s}',**fn(g)))
 return out
for df in [L,R]:
 df['pre_move_band']=pd.cut(df.pre_move,[-np.inf,-100,-20,20,100,np.inf],labels=['countertrend >$1','countertrend $0.20–1','flat ±$0.20','aligned $0.20–1','aligned >$1']);df['spread_band']=pd.cut(df.spread,[-np.inf,15,25,50,100,np.inf],labels=['<=15c','16–25c','26–50c','51–100c','>100c'])
L['hold_band']=pd.cut(L.record_hold_ms,[-1,5000,10000,15000,30000,60000,np.inf],labels=['0–5s','5–10s','10–15s','15–30s','30–60s','>60s']);pd.DataFrame(groups(L,record,'ledger')).to_csv(D/'recorded_lifecycle.csv',index=False);pd.DataFrame(groups(L,path,'ledger')+groups(R,path,'R99')).to_csv(D/'fixed_horizon.csv',index=False)
# conditional recovery and early loss mark distribution using strictly covered same cohort; distinguish never positive yet vs previously profitable by first30
out=[]
for src,df in [('ledger',L),('R99',R)]:
 for side,g in [('ALL',df)]+list(df.groupby('side')):
  v=g[g.strict==1]
  for t in [5,10,15,20]:
   for low,high in [(-100000,-200),(-200,-100),(-100,-50),(-50,1),(1,51),(51,101),(101,100000)]:
    z=v[(v[f'mark{t}']>=low)&(v[f'mark{t}']<high)];never=z[(z.first30<0)|(z.first30>t*1000)];out.append(dict(source=src,side=side,age=t,mark_low_c=low,mark_high_exclusive_c=high,n=len(z),not_yet_profitable=len(never),first_profit_later=int((never.first30>t*1000).sum()),prior_profit=int((z.first30>=0).sum()-(z.first30>t*1000).sum()),median_peak=z.peak30.median()/100,median_mae=z.mae30.median()/100))
pd.DataFrame(out).to_csv(D/'conditional_recovery.csv',index=False)
# illustrative policy diagnostic only; conditional on strictly covered 30s, next quote execution; unresolved explicitly reported. No selection or tuning.
out=[]
for src,df in [('ledger',L),('R99',R)]:
 for side,g in [('ALL',df)]+list(df.groupby('side')):
  v=g[g.strict==1]
  for p in ['timer28']+names[40:58]:
   a=v[p];k=a!=NA;z=a[k];out.append(dict(source=src,side=side,policy=p,strict=len(v),resolved=int(k.sum()),unknown=int((~k).sum()),wins=int((z>0).sum()),net=z.sum()/100,mean=z.mean()/100,gross_positive=z[z>0].sum()/100,gross_negative=z[z<0].sum()/100,oracle_on_resolved=v.loc[k,'peak30'].sum()/100,oracle_winners=int((v.loc[k,'peak30']>0).sum()),winner_lost=int(((z<=0)&(v.loc[k,'peak30']>0)).sum())))
pd.DataFrame(out).to_csv(D/'diagnostic_policies.csv',index=False)
# recorded exit as retrospective selection, post-exit upside conditional source recorded exits within 30s (not an achievable trailing rule)
co=L[(L.strict==1)&(L.record_exit_age30!=NA)];rows=[]
for side,g in [('ALL',co)]+list(co.groupby('side')):
 for label,z in [('all',g),('winner',g[g.win]),('loss',g[~g.win])]:
  # extra_after_record_exit30 includes earlier missed peak; explicitly not post-exit only
  rows.append(dict(side=side,cohort=label,n=len(z),record_net=z.record_net.sum()/100,oracle30=z.peak30.sum()/100,oracle_minus_record=z.extra_after_record_exit30.sum()/100,record_peak_giveback=z.record_giveback.sum()/100,record_exit_below_best30=int((z.extra_after_record_exit30>0).sum())))
pd.DataFrame(rows).to_csv(D/'record_exit_vs_oracle.csv',index=False)
print('DONE',len(L),len(R))
