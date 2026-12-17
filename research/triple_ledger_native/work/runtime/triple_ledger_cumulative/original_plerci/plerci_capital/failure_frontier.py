"""Retrospective action envelope for remaining losing accounts. Not a policy or realizable account counterfactual."""
from pathlib import Path
import sys,numpy as np,pandas as pd
D=Path(__file__).resolve().parent;T=Path('/tmp/plerci_capital');sys.path.insert(0,str(D.parent/'plerci_seq'))
import chain_replay as R
x=pd.concat([pd.read_csv(p) for p in D.glob('fresh_*_admission.csv')]);x=x.query("period=='day' and net<0");rows=[];summ=[]
for m,group in x.groupby('month'):
 q,n,f,s,z,a,dates,times,cohorts=R.inputs(m)
 for _,r in group.iterrows():
  p=np.load(T/f'trace_{r.key}_admission_{int(r.latency)}.npz');i=p['i'];o=p['o'];lo=int(p['lo']);st=p['status'];order=np.lexsort((i,o[:,1]));bal=100.;rr=[]
  for i0,j in zip(i[order],o[order]):
   ff=int(f[i0]);ee=int(j[1]);lat=int(R.delay_vector(q,np.array([ff],'i4'),np.array([s[i0]],'i1'),int(r.latency))[0]);
   # Every observed quote after fill is a potential protective request; next executable ordinal, including delay.
   # Only compare exits before actual closure, with strict sub-30-second fills. Hindsight envelope, no policy.
   anchor=np.arange(ff+1,ee,dtype='i8');ready=np.maximum(anchor+1,np.searchsorted(times,times[anchor]+lat,'left'));ok=(ready<ee)&(ready<len(q));anchor=anchor[ok];ready=ready[ok];ok=times[ready]-times[ff]<30000;anchor=anchor[ok];ready=ready[ok];cash=(q['b'][ff]-q['a'][ready]-2 if s[i0] else q['b'][ready]-q['a'][ff]-2)/100.;k=int(cash.argmax()) if len(cash) else -1;best=float(cash[k]) if k>=0 else np.nan
   later=np.flatnonzero((st==3)&(f[lo:lo+len(st)]>ee));next_margin=np.nan
   if len(later):
    nxt=lo+later[0];nn=f[nxt];next_margin=(float(q['b'][nn] if s[nxt] else q['a'][nn])/50.+q['a'][nn]-q['b'][nn]+2)/100.
   gap=int(np.diff(times[ff:ee+1]).max()) if ee>ff else 0;close=float(j[5]/100.);r0=dict(month=m,date=r.key,latency=int(r.latency),id=int(i0),balance_before=bal,net=close,balance_after=bal+close,assigned_delay=lat,first_quote_delay_ms=int(times[ff+1]-times[ff]),largest_gap_ms=gap,actionable_quotes=len(cash),best_earlier_cash=best,best_cash_saving=best-close if np.isfinite(best) else np.nan,best_request_age_ms=int(times[anchor[k]]-times[ff]) if k>=0 else np.nan,best_fill_age_ms=int(times[ready[k]]-times[ff]) if k>=0 else np.nan,next_rejected_margin=next_margin,can_cover_first_rejection=int(np.isfinite(best) and np.isfinite(next_margin) and bal+best>=next_margin),actual_close_age_ms=int(times[ee]-times[ff]));rows.append(r0);rr.append(r0);bal+=close
  assert abs(bal-r.ending_balance)<1e-6
  final=rr[-1] if rr else None;summ.append(dict(month=m,date=r.key,latency=int(r.latency),closed=int(r.closed),net=r.net,min_equity=r.min_equity,losses=sum(j['net']<0 for j in rr),final_loss=final['net'] if final else np.nan,final_best_earlier_cash=final['best_earlier_cash'] if final else np.nan,final_cover_first_rejection=final['can_cover_first_rejection'] if final else 0))
pd.DataFrame(rows).to_csv(D/'remaining_failure_frontier.csv',index=False);pd.DataFrame(summ).to_csv(D/'remaining_failure_summary.csv',index=False);print(pd.DataFrame(summ).to_string(index=False))
