"""Fourth widened cycle: observed quote-impairment watchdog, standalone and cooperative."""
from replay import *
import pickle
sf=TMP/'watchdog_state.pkl';spec=[(name,mode,lat,risk) for name,mode in [('watchdog',6),('watchdog_tail',7)] for lat in [0,1000] for risk in [0,1] if (mode==6 or risk)]
fspec=[('watchdog',6,lat) for lat in [0,1000]]+[('watchdog_tail',7,lat) for lat in [0,1000]]
states={k:init(100 if k[3] else 500) for k in spec};fresh={};complete=[]
if sf.exists():states,fresh,complete=pickle.loads(sf.read_bytes())
for m in map(int,sys.argv[1:]):
 if m in complete:continue
 q=qload(m);n=len(q);v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];dates=pd.to_datetime(v['fill_ms'],unit='ms');z=dict(np.load(f'/tmp/whatif_v3/scores{m:02}.npz'));ee=dict(np.load(TMP/f'early{m:02}.npz'));tail=np.load(TMP/f'tail_pred{m:02}.npz')['pred']
 if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:q=np.concatenate([q,qload(m+1)[:1]])
 rows=[];daily=[];fs=[];attrib=[];failure=[]
 for sp in spec:
  name,mode,lat,risk=sp;st=states[sp];o,d=call(q,n,f,s,z,ee,tail,mode,lat,risk,st,1);base=v[f'hft07_hft09_risk100_{lat}' if risk else f'hft07_hft09_{lat}'];cash=o[:,5];bc=base[:,5];u=o[:,14].astype(bool);a=(base[:,14]==1)&u;policy=name+'_risk' if risk else name;rows.append(dict(month=m,policy=policy,latency=lat,**row(o,f,q,st,d),**{f'diag_{k}':int(val) for k,val in zip(DKEY,d)}));chg=np.flatnonzero((o[:,:15]!=base).any(1)|(o[:,15]>0));np.savez_compressed(TMP/f'diff_{m:02}_{policy}_{lat}.npz',i=chg.astype('i4'),o=o[chg]);attrib.append(dict(month=m,policy=policy,latency=lat,changed=len(chg),paired=int(a.sum()),cash_delta=(cash-bc).sum()/100,paired_cash_delta=(cash[a]-bc[a]).sum()/100,old_win_to_loss=int((a&(bc>0)&(cash<0)).sum()),old_loss_to_win=int((a&(bc<0)&(cash>0)).sum()),old_win_to_nonpos=int((a&(bc>0)&(cash<=0)).sum()),old_loss_reduced=int((a&(bc<0)&(cash>bc)).sum())));dd=pd.DataFrame(dict(day=dates.strftime('%Y-%m-%d'),scheduled=1,closed=o[:,14],wins=(cash>0)&u,losses=(cash<0)&u,gross_win=np.maximum(cash,0)/100,gross_loss=np.minimum(cash,0)/100,net=cash/100,early=(o[:,15]==1).astype(int),watchdog=(o[:,15]==2).astype(int),late=o[:,7],gap=o[:,6],margin_reject=o[:,0]==3,capacity_reject=o[:,0]==2,stopout=o[:,10]));daily.append(dd.groupby('day').sum().reset_index().assign(policy=policy,latency=lat,month=m));print('WATCH',m,policy,lat,round(cash.sum()/100,2),int((o[:,15]==2).sum()),int(o[:,7].sum()),flush=True)
 for typ,labels in [('day',dates.strftime('%Y-%m-%d')),('week',(dates.normalize()-pd.to_timedelta(dates.weekday,unit='D')).strftime('%Y-%m-%d')),('month',dates.strftime('%Y-%m'))]:
  cuts=np.r_[0,np.flatnonzero(labels[1:]!=labels[:-1])+1,len(labels)]
  for lo,hi in zip(cuts[:-1],cuts[1:]):
   label=labels[lo];start=int(f[lo]);end=min(len(q),int(np.searchsorted(q['t'],q['t'][f[hi-1]]+31000,'right'))+1)
   for name,mode,lat in fspec:
    key=(typ,label,name,lat);st=fresh.setdefault(key,init());o,d=call(q,n,f,s,z,ee,tail,mode,lat,1,st,1,start,end,lo,hi);fs.append(dict(month=m,period=typ,key=label,policy=name,latency=lat,**row(o,f[lo:hi],q,st,d)))
   if typ=='day':
    # independent daily baseline witness, retained only for losing or blocked days, for causal forensic widening.
    st=init();o,d=call(q,n,f,s,z,ee,tail,0,0,1,st,1,start,end,lo,hi)
    if o[:,5].sum()<0 or not o[:,14].any():
     for i in np.flatnonzero(o[:,14]):
      e=int(f[lo+i]);x=int(o[i,1]);tr=q[e:x+1];mark=np.where(s[lo+i],q['b'][e]-tr['a']-2,tr['b']-q['a'][e]-2);gg=np.flatnonzero(np.diff(tr['t'])>2000);first=int(gg[0]) if len(gg) else -1
      failure.append(dict(day=label,fill_ordinal=e,exit_ordinal=x,side=int(s[lo+i]),entry_price=int(o[i,11])/100,net=o[i,5]/100,mae=mark.min()/100,mfe=mark.max()/100,hold=(q['t'][x]-q['t'][e])/1000,first_gap_s=(tr['t'][first]-tr['t'][0])/1000 if first>=0 else np.nan,prior_gap_mark=mark[first]/100 if first>=0 else np.nan,first_gap_duration=(tr['t'][first+1]-tr['t'][first])/1000 if first>=0 else np.nan,first_resume_mark=mark[first+1]/100 if first>=0 else np.nan))
     if not o[:,14].any():failure.append(dict(day=label,entry_price=float(np.min(np.where(s[lo:hi],q['b'][f[lo:hi]],q['a'][f[lo:hi]])))/100,net=0,mae=np.nan,mfe=np.nan,hold=np.nan))
 for pref,df in [('watch_full',pd.DataFrame(rows)),('watch_daily',pd.concat(daily)),('watch_fresh',pd.DataFrame(fs)),('watch_attribution',pd.DataFrame(attrib)),('failure_witness',pd.DataFrame(failure))]:df.to_csv(D/f'{pref}_{m:02}.csv',index=False)
 complete.append(m);tmp=sf.with_suffix('.tmp');tmp.write_bytes(pickle.dumps((states,fresh,complete)));tmp.replace(sf);print('WATCH_DONE',m,flush=True)
