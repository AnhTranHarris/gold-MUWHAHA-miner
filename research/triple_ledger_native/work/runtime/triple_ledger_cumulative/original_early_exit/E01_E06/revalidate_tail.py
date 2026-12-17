"""Revalidate only the affected tail policy after fixing uninitialized risk state."""
from replay import *
import pickle
sf=TMP/'state.npz';saved=pickle.loads(sf.read_bytes());states=saved['states'];fresh=saved['fresh'];complete=saved['complete'];spec=[('tail_risk',5,lat,1,1) for lat in [0,1000]]
for k in spec:states[k]=init()
fresh={k:v for k,v in fresh.items() if k[2]!='tail'};checks=[]
for m in complete:
 q=qload(m);n=len(q);v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];dates=pd.to_datetime(v['fill_ms'],unit='ms');z=dict(np.load(f'/tmp/whatif_v3/scores{m:02}.npz'));ee=dict(np.load(TMP/f'early{m:02}.npz'));tail=np.load(TMP/f'tail_pred{m:02}.npz')['pred']
 if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:q=np.concatenate([q,qload(m+1)[:1]])
 rows=[];daily=[];fs=[];diffs=[]
 for sp in spec:
  name,mode,lat,risk,guard=sp;st=states[sp];o,d=call(q,n,f,s,z,ee,tail,mode,lat,risk,st,guard);base=v[f'hft07_hft09_risk100_{lat}'];u=o[:,14].astype(bool);a=(base[:,14]==1)&u;cash=o[:,5];bc=base[:,5];r=row(o,f,q,st,d);rows.append(dict(month=m,policy=name,latency=lat,**r,**{f'diag_{k}':int(val) for k,val in zip(DKEY,d)}));chg=np.flatnonzero((o[:,:15]!=base).any(1)|(o[:,15]>0));diffs.append(dict(month=m,policy=name,latency=lat,changed=len(chg),paired=int(a.sum()),cash_delta=(cash-bc).sum()/100,paired_cash_delta=(cash[a]-bc[a]).sum()/100,old_win_to_loss=int((a&(bc>0)&(cash<0)).sum()),old_loss_to_win=int((a&(bc<0)&(cash>0)).sum()),old_win_to_nonpos=int((a&(bc>0)&(cash<=0)).sum()),old_loss_reduced=int((a&(bc<0)&(cash>bc)).sum())))
  p=TMP/f'diff_{m:02}_{name}_{lat}.npz';old=np.load(p);checks.append(dict(month=m,scope='continuous',latency=lat,identical=np.array_equal(old['i'],chg)&np.array_equal(old['o'],o[chg]),early=int(o[:,15].sum())));np.savez_compressed(p,i=chg.astype('i4'),o=o[chg]);dd=pd.DataFrame(dict(day=dates.strftime('%Y-%m-%d'),scheduled=1,closed=o[:,14],wins=(cash>0)&u,losses=(cash<0)&u,gross_win=np.maximum(cash,0)/100,gross_loss=np.minimum(cash,0)/100,net=cash/100,early=o[:,15],late=o[:,7],gap=o[:,6],margin_reject=o[:,0]==3,capacity_reject=o[:,0]==2,stopout=o[:,10]));daily.append(dd.groupby('day').sum().reset_index().assign(policy=name,latency=lat,month=m))
 for typ,labels in [('day',dates.strftime('%Y-%m-%d')),('week',(dates.normalize()-pd.to_timedelta(dates.weekday,unit='D')).strftime('%Y-%m-%d')),('month',dates.strftime('%Y-%m'))]:
  cuts=np.r_[0,np.flatnonzero(labels[1:]!=labels[:-1])+1,len(labels)]
  for lo,hi in zip(cuts[:-1],cuts[1:]):
   label=labels[lo];start=int(f[lo]);end=min(len(q),int(np.searchsorted(q['t'],q['t'][f[hi-1]]+31000,'right'))+1)
   for lat in [0,1000]:
    key=(typ,label,'tail',lat);st=fresh.setdefault(key,init());o,d=call(q,n,f,s,z,ee,tail,5,lat,1,st,1,start,end,lo,hi);fs.append(dict(month=m,period=typ,key=label,policy='tail',latency=lat,**row(o,f[lo:hi],q,st,d)))
 for pref,items,name in [('full',pd.DataFrame(rows),'tail_risk'),('daily',pd.concat(daily),'tail_risk'),('fresh',pd.DataFrame(fs),'tail'),('attribution',pd.DataFrame(diffs),'tail_risk')]:
  p=D/f'{pref}_{m:02}.csv';old=pd.read_csv(p);pd.concat([old[old.policy!=name],items],ignore_index=True).to_csv(p,index=False)
 print('TAIL_REVALIDATED',m,len(fs),flush=True)
pd.DataFrame(checks).to_csv(D/'tail_revalidation.csv',index=False);sf.write_bytes(pickle.dumps(dict(states=states,fresh=fresh,complete=complete)))
