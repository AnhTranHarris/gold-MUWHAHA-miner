"""Verify the recovered watchdog's timer events from the preceding observed quote, not the resumed quote."""
import mixed as M
from mixed import np,pd
from pathlib import Path
D=Path(__file__).resolve().parent
rows=[];summary=[]
for m,key in [(3,'2026-03-30'),(4,'2026-04-20')]:
 q=M.qload(m);n=len(q);v=np.load(M.V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];z=dict(np.load(f'/tmp/whatif_v3/scores{m:02}.npz'));a=dict(np.load(M.T/f'next{m:02}.npz'));pred=np.ascontiguousarray(a['pred'][:,0]);dates=pd.to_datetime(v['fill_ms'],unit='ms').strftime('%Y-%m-%d');ii=np.flatnonzero(dates==key);lo,hi=int(ii[0]),int(ii[-1]+1);t=np.ascontiguousarray(q['t']);end=min(len(q),int(np.searchsorted(t,t[f[hi-1]]+31000,'right'))+1)
 for lat in [0,250,1000,-2]:
  o,r=M.run_mixed(q,n,f,s,z,a,pred,12,lat,1,lo,hi,int(f[lo]),end,100);idx=np.flatnonzero(o[:,15]==2);ff=f[lo+idx];ss=s[lo+idx];rt=o[idx,3];last=np.searchsorted(t,rt,'right')-1;mark=np.where(ss,q['b'][ff]-q['a'][last]-2,q['b'][last]-q['a'][ff]-2);assert np.all(rt==t[last]+2000) and np.all(mark<0) and np.all(o[idx,2]<0);assert np.all(t[last+1]>rt);summary.append(dict(date=key,latency=lat,watchdog_events=len(idx),**r));
  for k,i in enumerate(idx):rows.append(dict(date=key,latency=lat,parent_id=int(lo+i),last_quote_ms=int(t[last[k]]),request_ms=int(rt[k]),prior_mark_cents=int(mark[k]),next_quote_ms=int(t[last[k]+1]),exit_ms=int(o[i,4]),net_cents=int(o[i,5]),late=int(o[i,7])))
pd.DataFrame(rows).to_csv(D/'watchdog_verified_events.csv',index=False);pd.DataFrame(summary).to_csv(D/'watchdog_verified_witnesses.csv',index=False);print(pd.DataFrame(summary)[['date','latency','watchdog_events','net','closed','min_equity','late']].to_string(index=False))
