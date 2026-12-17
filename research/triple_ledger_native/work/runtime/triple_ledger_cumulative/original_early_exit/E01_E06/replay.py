"""Unified chronological replay, all original V3 hold/exit coefficients unchanged."""
from train import *
import time
DLL=C.CDLL(str(TMP/'stream_early.so'));DLL.stream.argtypes=[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[P,I,I,I] # offE,jE,gateE,forecastE,tailE; mode,guard,start
COLS=16;DCOLS=23
SKEY=['bal','peak','min_eq','max_dd','max_dd_pct','min_bal','min_free','min_level','max_margin','max_open','quote_count']
DKEY=['ticks','closed','late','gap','forced','actual_ledger','corrective_ledger','unused','missing_hft09_score','hft09_proposals','hft09_selected','stopout_requests','entry_attempts','capacity_reject','margin_reject','admitted','unresolved','schedule_seen','remaining_open','early','deadline_entry_block','overdue_pending_quotes','stale_watchdog']
def init(cap=100):return np.array([cap*100,cap*100,cap*100,0,0,cap*100,1e20,1e20,0,0,0],'f8')
def call(q,real_n,f,s,z,ee,tail,mode,lat,risk,st,guard=1,start=0,end=None,lo=0,hi=None):
 if hi is None:hi=len(f)
 if end is None:end=len(q)
 o=np.zeros((hi-lo,COLS),'i8');o[:,1:5]=-1;d=np.zeros(DCOLS,'i8');g=ee['c'+str(mode)] if 1<=mode<=3 else ee['c2'];prior=st[0]
 ptr=[z['off7'][lo:hi+1],z['j7'],z['ch7'],z['off9'][lo:hi+1],z['j9'],z['score9'],z['pred9'],z['mask9']]
 DLL.stream(q.ctypes.data,end,real_n,f[lo:hi].ctypes.data,s[lo:hi].ctypes.data,hi-lo,*[x.ctypes.data for x in ptr],2,lat,risk,st.ctypes.data,o.ctypes.data,d.ctypes.data,ee['off'][lo:hi+1].ctypes.data,ee['j'].ctypes.data,g.ctypes.data,ee['p2'].ctypes.data,tail.ctypes.data,mode,guard,start)
 assert d[17]==hi-lo and (o[:,0]>0).all() and d[18]==0,(lo,hi,d.tolist());assert o[:,5].sum()==round(st[0]-prior);assert d[1]==o[:,14].sum();assert d[19]==(o[:,15]==1).sum() and d[22]==(o[:,15]==2).sum();u=o[:,14].astype(bool);j=o[u,1];ff=f[lo:hi][u];ss=s[lo:hi][u];assert np.all(j>ff);assert np.array_equal(o[u,5],np.where(ss,q['b'][ff]-q['a'][j]-2,q['b'][j]-q['a'][ff]-2));assert (q['t'][j]>=o[u,3]+lat).all();assert (j[o[u,2]>=0]>o[u,2][o[u,2]>=0]).all();assert (q['t'][j[o[u,2]<0]]>o[u,3][o[u,2]<0]).all();assert st[9]<=3;return o,d

def row(o,f,q,st,diag):
 u=o[:,14].astype(bool);v=o[u,5]/100;w=v[v>0];l=v[v<0];hold=(o[u,4]-q['t'][f[u]])/1000
 return dict(scheduled=len(f),closed=int(u.sum()),wins=len(w),losses=len(l),gross_win=w.sum(),gross_loss=l.sum(),net=v.sum(),avg_win=w.mean() if len(w) else np.nan,avg_loss=l.mean() if len(l) else np.nan,net_per_trade=v.mean() if len(v) else np.nan,late=int(o[:,7].sum()),gap=int(o[:,6].sum()),max_hold=hold.max() if len(hold) else 0,worst=v.min() if len(v) else 0,early=int((o[:,15]==1).sum()),watchdog=int((o[:,15]==2).sum()),margin_reject=int((o[:,0]==3).sum()),capacity_reject=int((o[:,0]==2).sum()),stopout=int(o[:,10].sum()),min_equity=st[2]/100,max_drawdown=st[3]/100,max_dd_pct=st[4],min_free=st[6]/100,min_margin_level=st[7],ending_balance=st[0]/100,deadline_entry_block=int(diag[20]))

def main():
 # Complete nine-month cash replay and continuous $100; fresh account day/week/month simulations independent.
 spec=[('v3_parity',0,0,0,0),('guard_control',0,0,0,1),('transfer',2,0,0,1),('transfer',2,250,0,1),('transfer',2,1000,0,1)]
 spec += [(name,mode,lat,1,1) for name,mode in [('guard_risk',0),('transfer_risk',2),('reserve_risk',4),('tail_risk',5)] for lat in [0,1000]]
 freshspec=[(name,mode,lat) for name,mode in [('guard',0),('transfer',2),('reserve',4),('tail',5)] for lat in [0,1000]]
 # states persisted per month, checkpoint immutable results; use last state to resume
 sf=TMP/'state.npz';states={k:init(100 if k[3] else 500) for k in spec};fresh={};complete=[]
 if sf.exists():
  import pickle
  a=pickle.loads(sf.read_bytes());states=a['states'];fresh=a['fresh'];complete=a['complete']
 for m in (list(map(int,sys.argv[1:])) or list(range(1,10))):
  if m in complete:continue
  t0=time.time();q=qload(m);n=len(q);v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];dates=pd.to_datetime(v['fill_ms'],unit='ms');z=dict(np.load(f'/tmp/whatif_v3/scores{m:02}.npz'));ee=dict(np.load(TMP/f'early{m:02}.npz'));tail=np.load(TMP/f'tail_pred{m:02}.npz')['pred'];assert np.array_equal(ee['off'],np.load(TMP/f'target{m:02}.npz')['off']);assert len(ee['off'])==len(f)+1
  if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:
   nxt=qload(m+1);assert nxt['t'][0]-q['t'][-1]>31000;q=np.concatenate([q,nxt[:1]])
  print('REPLAY',m,len(f),flush=True);rows=[];daily=[];fs=[];diffs=[]
  for sp in spec:
   name,mode,lat,risk,guard=sp;st=states[sp];o,d=call(q,n,f,s,z,ee,tail,mode,lat,risk,st,guard);assert d[0]==n
   if name=='v3_parity':assert np.array_equal(o[:,:15],v['hft07_hft09_0']),f'parity {m}'
   base=v[f'hft07_hft09_{lat}'] if not risk else v[f'hft07_hft09_risk100_{lat}'];u=o[:,14].astype(bool);a=(base[:,14]==1)&u;cash=o[:,5];bc=base[:,5];r=row(o,f,q,st,d);rows.append(dict(month=m,policy=name,latency=lat,**r,**{f'diag_{k}':int(val) for k,val in zip(DKEY,d)}));chg=np.flatnonzero((o[:,:15]!=base).any(1)|(o[:,15]>0));diffs.append(dict(month=m,policy=name,latency=lat,changed=len(chg),paired=int(a.sum()),cash_delta=(cash-bc).sum()/100,paired_cash_delta=(cash[a]-bc[a]).sum()/100,old_win_to_loss=int((a&(bc>0)&(cash<0)).sum()),old_loss_to_win=int((a&(bc<0)&(cash>0)).sum()),old_win_to_nonpos=int((a&(bc>0)&(cash<=0)).sum()),old_loss_reduced=int((a&(bc<0)&(cash>bc)).sum())))
   np.savez_compressed(TMP/f'diff_{m:02}_{name}_{lat}.npz',i=chg.astype('i4'),o=o[chg]);dd=pd.DataFrame(dict(day=dates.strftime('%Y-%m-%d'),scheduled=1,closed=o[:,14],wins=(cash>0)&u,losses=(cash<0)&u,gross_win=np.maximum(cash,0)/100,gross_loss=np.minimum(cash,0)/100,net=cash/100,early=o[:,15],late=o[:,7],gap=o[:,6],margin_reject=o[:,0]==3,capacity_reject=o[:,0]==2,stopout=o[:,10]));daily.append(dd.groupby('day').sum().reset_index().assign(policy=name,latency=lat,month=m));print('FULL',name,lat,r['net'],r['early'],r['late'],flush=True)
  # all daily, weekly, monthly fresh account starts. A group spanning a month keeps cash state.
  for typ,labels in [('day',dates.strftime('%Y-%m-%d')),('week',(dates.normalize()-pd.to_timedelta(dates.weekday,unit='D')).strftime('%Y-%m-%d')),('month',dates.strftime('%Y-%m'))]:
   cuts=np.r_[0,np.flatnonzero(labels[1:]!=labels[:-1])+1,len(labels)];
   for lo,hi in zip(cuts[:-1],cuts[1:]):
    label=labels[lo];start=int(f[lo]);end=min(len(q),int(np.searchsorted(q['t'],q['t'][f[hi-1]]+31000,'right'))+1)
    for name,mode,lat in freshspec:
     key=(typ,label,name,lat);st=fresh.setdefault(key,init());o,d=call(q,n,f,s,z,ee,tail,mode,lat,1,st,1,start,end,lo,hi);fs.append(dict(month=m,period=typ,key=label,policy=name,latency=lat,**row(o,f[lo:hi],q,st,d)))
  pd.DataFrame(rows).to_csv(D/f'full_{m:02}.csv',index=False);pd.concat(daily).to_csv(D/f'daily_{m:02}.csv',index=False);pd.DataFrame(fs).to_csv(D/f'fresh_{m:02}.csv',index=False);pd.DataFrame(diffs).to_csv(D/f'attribution_{m:02}.csv',index=False)
  complete.append(m);import pickle;tmp=sf.with_suffix('.tmp');tmp.write_bytes(pickle.dumps(dict(states=states,fresh=fresh,complete=complete)));tmp.replace(sf);print('MONTH_DONE',m,round(time.time()-t0,1),flush=True)
if __name__=='__main__':main()
