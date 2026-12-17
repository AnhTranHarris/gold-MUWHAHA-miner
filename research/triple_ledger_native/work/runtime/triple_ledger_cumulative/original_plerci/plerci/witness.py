from replay_budget import *
rows=[]
for m,day in [(2,None),(3,'2026-03-30'),(4,'2026-04-20')]:
 q=qload(m);n=len(q);v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];z=dict(np.load(f'/tmp/whatif_v3/scores{m:02}.npz'));a=dict(np.load(T/f'budget{m:02}.npz'));pred=np.ascontiguousarray(a['pred'][:,0]);dates=pd.to_datetime(v['fill_ms'],unit='ms').strftime('%Y-%m-%d');ii=np.arange(len(f)) if day is None else np.flatnonzero(dates==day);lo,hi=int(ii[0]),int(ii[-1])+1
 if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:q=np.concatenate([q,qload(m+1)[:1]])
 end=min(len(q),int(np.searchsorted(q['t'],q['t'][f[hi-1]]+31000,'right'))+1);rr={}
 for name,mode in [('control',0),('budget',2),('capital',3),('dual',4)]:
  o,r=run(q,n,f,s,z,a,pred,mode,0,1,lo,hi,int(f[lo]),end,100);rr[name]=o;print(m,day,name,r['net'],r['closed'],r['min_equity'])
 for name,o in rr.items():
  ix=np.flatnonzero(o[:,14]);order=ix[np.argsort(o[ix,1],kind='stable')];bal=10000
  for k,i in enumerate(order[:30]):
   j=o[i,1];req=o[i,2];entry=f[i+lo];mark=(q[entry]['b']-q[req]['a']-2 if s[i+lo] else q[req]['b']-q[entry]['a']-2) if req>=0 else np.nan
   net=int(o[i,5]);b0=bal;bal+=net;need=q[j]['a']/50.+q[j]['a']-q[j]['b']+2;rows.append(dict(month=m,scope=day or 'fresh_month',policy=name,k=k,row=i+lo,side=int(s[i+lo]),fill_ms=int(q[entry]['t']),exit_ms=int(q[j]['t']),request_mark_cents=mark,net_cents=net,balance_before=b0,balance_after=bal,current_affordability_cents=need,capital_shortfall_cents=max(0,need-bal),early=int(o[i,15]),control_same_row_net=int(rr['control'][i,5]),control_same_row_admitted=int(rr['control'][i,0]==1)))
pd.DataFrame(rows).to_csv(D/'capital_failure_witness.csv',index=False)
