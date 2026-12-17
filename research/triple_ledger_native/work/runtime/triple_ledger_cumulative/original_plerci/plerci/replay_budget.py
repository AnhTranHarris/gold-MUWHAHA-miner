"""Full quote-clock integrated simulation with exact baseline parity and atomic month/scenario receipts."""
from fit import *
S=C.CDLL(str(T/'stream_budget.so'));S.stream.argtypes=[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[C.c_double,C.c_double,I,I,I] # actually 4? off,j,event,forecast
DKEY=['ticks','closed','late','gap','forced','hft09_actual','hft09_corrective','unused','missing_hft09_score','hft09_proposals','hft09_selected','stopout_requests','entry_attempts','capacity_reject','margin_reject','admitted','unresolved','schedule_seen','remaining_open','early','deadline_entry_block','overdue_pending_quotes','stale_watchdog','actual','corrective','ledger_queries','capital_only','early_ev0','early_ev1','early_ev2','early_ev3','early_ev4','early_ev5']
POL=[('control',0,0),('role_cash',1,0),('budget',2,0),('budget_capital',3,0),('budget_dual',4,0)]
def init(cap):return np.array([cap*100,cap*100,cap*100,0,0,cap*100,1e20,1e20,0,0,0],'f8')
def run(q,n,f,s,z,a,pred,mode,lat,risk,lo=0,hi=None,start=0,end=None,cap=500):
 if hi is None:hi=len(f)
 if end is None:end=len(q)
 st=init(cap);o=np.zeros((hi-lo,16),'i8');o[:,1:5]=-1;d=np.zeros(33,'i8');ptr=[z['off7'][lo:hi+1],z['j7'],z['ch7'],z['off9'][lo:hi+1],z['j9'],z['score9'],z['pred9'],z['mask9']];S.stream(q.ctypes.data,end,n,f[lo:hi].ctypes.data,s[lo:hi].ctypes.data,hi-lo,*[x.ctypes.data for x in ptr],2,lat,risk,st.ctypes.data,o.ctypes.data,d.ctypes.data,a['off'][lo:hi+1].ctypes.data,a['j'].ctypes.data,a['typ'].ctypes.data,pred.ctypes.data,float(a['prior_mean']),float(a['loss_weight']),mode,int(risk),start)
 assert d[17]==hi-lo and d[18]==0 and (o[:,0]>0).all() and o[:,5].sum()==round(st[0]-cap*100) and st[9]<=3,(d.tolist(),lo,hi)
 u=o[:,14].astype(bool);jj=o[u,1];ff=f[lo:hi][u];ss=s[lo:hi][u];val=o[u,5];assert np.array_equal(val,np.where(ss,q['b'][ff]-q['a'][jj]-2,q['b'][jj]-q['a'][ff]-2));assert np.all(jj>ff);assert (q['t'][jj]>=o[u,3]+lat).all();rq=o[u,2];rt=o[u,3];assert (jj[rq>=0]>rq[rq>=0]).all() and (q['t'][jj[rq<0]]>rt[rq<0]).all();assert (o[u,7]==(q['t'][jj]-q['t'][ff]>=30000)).all();assert d[19]==(o[:,15]==1).sum();
 # first eligible quote check (quote-timer requests use strict timestamp ordering, others strict ordinal)
 prev=np.maximum(jj-1,0);assert np.all((prev<=rq)| (q['t'][prev]<rt+lat)|((rq<0)&(q['t'][prev]<=rt)))
 cash=o[:,5]/100;w=cash[cash>0];l=cash[cash<0];return o,dict(scheduled=len(o),closed=int(u.sum()),wins=len(w),losses=len(l),gross_win=w.sum(),gross_loss=l.sum(),net=cash.sum(),avg_win=w.mean() if len(w) else np.nan,avg_loss=l.mean() if len(l) else np.nan,late=int(o[:,7].sum()),gap=int(o[:,6].sum()),margin_reject=int((o[:,0]==3).sum()),capacity_reject=int((o[:,0]==2).sum()),stopout=int(o[:,10].sum()),min_equity=st[2]/100,max_dd_pct=st[4],ending_balance=st[0]/100,worst=cash.min(),**{k:int(d[i]) for i,k in enumerate(DKEY) if k in ['ticks','early','actual','corrective','ledger_queries','capital_only'] or k.startswith('early_ev')})
def main(m,tag):
 q=qload(m);n=len(q);v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];z=dict(np.load(f'/tmp/whatif_v3/scores{m:02}.npz'));a=dict(np.load(T/f'{tag}{m:02}.npz'));dates=pd.to_datetime(v['fill_ms'],unit='ms').strftime('%Y-%m-%d');times=np.ascontiguousarray(q['t']);cuts=np.r_[0,np.flatnonzero(dates[1:]!=dates[:-1])+1,len(f)];
 if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:q=np.concatenate([q,qload(m+1)[:1]]);times=np.ascontiguousarray(q['t'])
 for name,mode,k in (POL if tag=='budget' else [('sequential',3,0),('sequential_dual',4,0)]):
  path=D/f'cash_{m:02}_{name}.csv';pred=np.ascontiguousarray(a['pred'][:,k]);
  if not path.exists():
   rows=[];daily=[]
   for lat in [0,250,1000]:
    o,r=run(q,n,f,s,z,a,pred,mode,lat,0);b=v[f'hft07_hft09_{lat}'];assert np.array_equal(o[:,:15],b) if not mode else True;assert r['ticks']==n;cash=o[:,5];bc=b[:,5];chg=np.flatnonzero((o[:,:15]!=b).any(1)|(o[:,15]>0));atomic(T/f'diff_{m:02}_{name}_{lat}.npz',i=chg.astype('i4'),o=o[chg]);rows.append(dict(month=m,policy=name,latency=lat,**r,delta=(cash-bc).sum()/100,win_to_nonpositive=int(((bc>0)&(cash<=0)).sum()),loss_to_win=int(((bc<0)&(cash>0)).sum()),five_plus_lost=int(((bc>=500)&(cash<500)).sum()),five_plus_gained=int(((bc<500)&(cash>=500)).sum())))
    dd=pd.DataFrame(dict(day=dates,scheduled=1,closed=o[:,14],wins=cash>0,losses=cash<0,gross_win=np.maximum(cash,0)/100,gross_loss=np.minimum(cash,0)/100,net=cash/100,late=o[:,7],early=o[:,15]==1));daily.append(dd.groupby('day').sum().reset_index().assign(month=m,policy=name,latency=lat));print('CASH',m,name,lat,r['net'],r['early'],r['late'],r['actual'],r['corrective'],flush=True)
   pd.concat(daily).to_csv(D/f'daily_{m:02}_{name}.csv',index=False);tmp=path.with_suffix('.tmp');pd.DataFrame(rows).to_csv(tmp,index=False);tmp.replace(path)
  # account-dependent mechanisms vs control & geometry cash only; no need repeat identical non-capital account ablations in first bounded test
  if name not in ('control','budget','budget_capital','budget_dual','sequential','sequential_dual'):continue
  path=D/f'fresh_{m:02}_{name}.csv'
  if path.exists():continue
  fresh=[]
  for typ,lo,hi in [('day',a0,a1) for a0,a1 in zip(cuts[:-1],cuts[1:])]+[('month',0,len(f))]:
   end=min(len(q),int(np.searchsorted(times,times[f[hi-1]]+31000,'right'))+1)
   for lat in [0,1000]:
    o,r=run(q,n,f,s,z,a,pred,mode,lat,1,lo,hi,int(f[lo]),end,100);fresh.append(dict(month=m,period=typ,key=dates[lo],policy=name,latency=lat,**r))
  tmp=path.with_suffix('.tmp');pd.DataFrame(fresh).to_csv(tmp,index=False);tmp.replace(path);print('FRESH',m,name,len(fresh),flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[2:]):main(m,sys.argv[1])
