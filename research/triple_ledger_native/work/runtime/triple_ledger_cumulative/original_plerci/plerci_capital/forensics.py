import sys,pathlib
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'plerci_seq'))
import chain_replay as R
from chain_replay import np,pd
old=pd.read_csv(D.parent/'plerci_seq'/'all_fresh_accounts.csv');old=old.query("policy=='chain_route' and period=='day'")
for m in (list(map(int,sys.argv[1:])) or range(3,10)):
 p=D/f'witness_{m:02}.csv'
 if p.exists():continue
 if not len(old[(old.month==m)&(old.net<0)]):continue
 q,n,f,s,z,a,dates,times,cohorts=R.inputs(m);tab=np.load(R.D/f'chain_table_{m:02}.npz')['reserve'];R.S.configure_chain(tab.ctypes.data);p0=np.load(R.T/f'forecast{m:02}.npz');pred=np.ascontiguousarray(np.column_stack([a['pred'][:,0],p0['joint']]),'f4');rows=[]
 for _,r in old[(old.month==m)&(old.net<0)].iterrows():
  lo,hi=np.flatnonzero(dates==r.key)[[0,-1]];hi+=1;end=min(len(q),int(np.searchsorted(times,times[f[hi-1]]+31000,'right'))+1);o,k=R.run_mixed(q,n,f,s,z,a,pred,13,int(r.latency),1,int(lo),int(hi),int(f[lo]),end,100);assert round(k['net'],2)==round(r.net,2) and k['closed']==r.closed
  u=np.flatnonzero(o[:,14]);u=u[np.lexsort((u,o[u,1]))];bal=100.
  for j in u:
   ff=f[lo+j];ee=o[j,1];tt=q['t'][ff:ee+1];cash=(q['b'][ff]-q['a'][ff:ee+1]-2 if s[lo+j] else q['b'][ff:ee+1]-q['a'][ff]-2);ix=int(np.argmax(np.diff(tt))) if len(tt)>1 else 0;g=int(tt[ix+1]-tt[ix]) if len(tt)>1 else 0
   rows.append(dict(month=m,date=r.key,latency=r.latency,id=int(lo+j),side=int(s[lo+j]),entry_ms=int(tt[0]),exit_ms=int(tt[-1]),duration_ms=int(tt[-1]-tt[0]),balance_before=bal,net=o[j,5]/100,balance_after=bal+o[j,5]/100,mfe=cash.max()/100,mae=cash.min()/100,max_gap_ms=g,mark_before_gap=cash[ix]/100,action=o[j,15],request_ms=o[j,3],entry_margin=(q['b'][ff] if s[lo+j] else q['a'][ff])/5000,pre_gap_ms=int(q['t'][ff]-q['t'][ff-1]),min_future_margin=float(np.min(np.where(s[lo:hi],q['b'][f[lo:hi]],q['a'][f[lo:hi]]))/5000)));bal+=o[j,5]/100
  print(r.key,r.latency,k['closed'],k['net'],flush=True)
 pd.DataFrame(rows).to_csv(p,index=False)
