"""Full chronological scenario driver. No V1/V2 exit requests used for inference."""
import os,sys,pathlib,json,time,ctypes as C
import numpy as np,pandas as pd
from precompute import ROOT,CACHE,RAW,W,Q,L,load_entries
DLL=C.CDLL(str(CACHE/'stream.so'));P=C.c_void_p;I=C.c_int
DLL.stream.argtypes=[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]
COLS=['status','exit_ordinal','request_ordinal','request_ms','exit_ms','net_cents','gap_exposed','late','hft07_commits','hft09_action','forced_stopout','entry_price','decision_ordinal','open_at_entry','resolved']
DKEY=['ticks','closed','late','gap','forced','actual_ledger','corrective_ledger','unused','missing_hft09_score','hft09_proposals','hft09_selected','stopout_requests','entry_attempts','capacity_reject','margin_reject','admitted','unresolved','schedule_seen','remaining_open']
SKEY=['bal','peak','min_eq','max_dd','max_dd_pct','min_bal','min_free','min_level','max_margin','max_open','quote_count']
SPECS=[(name,mode,lat,500,0) for name,mode in [('timer',0),('hft07',1),('hft07_hft09',2)] for lat in [0,250,1000]]+[(name,mode,lat,cap,1) for name,mode in [('timer',0),('hft07_hft09',2)] for cap in [100,500] for lat in [0,1000]]
def init(cap):return np.array([cap*100,cap*100,cap*100,0,0,cap*100,1e20,1e20,0,0,0],'f8')
def main():
 states=[init(c) for _,_,_,c,_ in SPECS];receipts=[];daily=[];attribution=[];t0=time.time()
 for m in range(1,10):
  q=np.memmap(RAW/f'month{m:02}.bin',dtype=Q,mode='r');n=len(q);e=load_entries(m);f=np.ascontiguousarray(e['fill_ordinal'],'i4');s0=e['side'];b=np.load(ROOT.parent/'whatif_build'/f'base_{m:02}.npz');assert np.array_equal(f,b['f']) and np.array_equal(s0,b['s']) and np.array_equal(q['t'][f],e['fill_ms']);assert np.array_equal(q['a'][f],e['fill_ask_cents']) and np.array_equal(q['b'][f],e['fill_bid_cents']);assert np.all(np.diff(q['t'])>=0);assert np.all(q['a']>=q['b']);# exact original oracle input; no exit/coverage used for order admission
  labels=np.empty((len(f),5),'i4');L.scan(q.ctypes.data,n,f.ctypes.data,len(f),labels.ctypes.data);s=np.ascontiguousarray(np.where(labels[:,0].astype(bool)&(labels[:,1]!=labels[:,2]),labels[:,2]>labels[:,1],s0),'i1');assert np.array_equal(s,b['cs']);assert np.array_equal(labels[:,0].astype(bool),b['covered']);assert np.array_equal(labels[:,1:3].max(1),b['oracle']);
  z=dict(np.load(CACHE/f'scores{m:02}.npz')); assert len(z['off7'])==len(f)+1 and len(z['off9'])==len(f)+1
  if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:
   nxt=np.memmap(RAW/f'month{m+1:02}.bin',dtype=Q,mode='r');assert nxt['t'][0]-q['t'][-1]>31000;q=np.concatenate([q,nxt[:1]]) # actual first following quote, no invented exit; month boundary gap
  day=pd.to_datetime(e['fill_ms'],unit='ms').strftime('%Y-%m-%d');scopes={'all_schedule':np.ones(len(f),bool),'oracle_covered':b['covered'],'exact_common':b['common']};save={}
  for si,(name,mode,lat,cap,risk) in enumerate(SPECS):
   start=states[si][0];out=np.zeros((len(f),len(COLS)),'i8');out[:,1:5]=-1;diag=np.zeros(len(DKEY),'i8');DLL.stream(q.ctypes.data,len(q),n,f.ctypes.data,s.ctypes.data,len(f),*[z[k].ctypes.data for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9']],mode,lat,risk,states[si].ctypes.data,out.ctypes.data,diag.ctypes.data);a=pd.DataFrame(out,columns=COLS);assert diag[0]==n and diag[17]==len(f);assert (a.status>0).all();assert int(a.resolved.sum())==diag[1];assert int((a.status==1).sum())==diag[15];assert int(a.net_cents.sum())==round(states[si][0]-start);u=a.resolved.astype(bool).to_numpy();x=a.exit_ordinal.to_numpy()[u];assert (x>f[u]).all();assert (a.exit_ms.to_numpy()[u]==q['t'][x]).all();assert np.array_equal(a.net_cents.to_numpy()[u],np.where(s[u]==0,q['b'][x]-q['a'][f[u]]-2,q['b'][f[u]]-q['a'][x]-2));rq=a.request_ordinal.to_numpy()[u];rt=a.request_ms.to_numpy()[u];assert (q['t'][x]>=rt+lat).all();assert (x[rq>=0]>rq[rq>=0]).all();assert (q['t'][x[rq<0]]>rt[rq<0]).all();assert diag[18]==0,('unsettled positions across boundary',m,si,diag[18]);assert states[si][9]<=3
   policy=f'{name}_risk{cap}' if risk else name;save[policy+'_'+str(lat)]=out;receipt=dict(month=m,policy=policy,latency=lat,initial_cash_cents=start,**dict(zip(DKEY,map(int,diag))),**dict(zip(SKEY,map(float,states[si]))));receipts.append(receipt)
   trusted=u&(a.gap_exposed.to_numpy()==0)&(a.late.to_numpy()==0);vv=a.net_cents.to_numpy();d=pd.DataFrame(dict(day=day,scheduled=1,admitted=(a.status==1).astype(int),resolved=a.resolved,capacity_reject=(a.status==2).astype(int),margin_reject=(a.status==3).astype(int),late=a.late,gap=a.gap_exposed,forced=a.forced_stopout,hft07_commits=a.hft07_commits,hft09_selected=(a.hft09_action>0).astype(int),trusted=trusted.astype(int)))
   for cohort,mask in scopes.items():
    for basis,valid in [('observed_fills',u),('strict_contiguous_under30',trusted)]:
     cash=np.where(valid,vv,0);df=d.assign(graded=valid.astype(int),wins=((cash>0)&valid).astype(int),losses=((cash<0)&valid).astype(int),breakeven=((cash==0)&valid).astype(int),gross_win=np.maximum(cash,0),gross_loss=np.minimum(cash,0),net=cash,max_hold_ms=np.where(valid,a.exit_ms.to_numpy()-e['fill_ms'],0));agg=df[mask].groupby('day').agg({c:('max' if c=='max_hold_ms' else 'sum') for c in df.columns if c!='day'}).reset_index();daily.append(agg.assign(policy=policy,latency=lat,cohort=cohort,basis=basis))
   if not risk:
    # Prior model outcome is a verification witness, loaded only after current simulation.
    prev=np.load(ROOT.parent/'whatif_build'/f'integrated_{m:02}.npz')
    old=b['timer'][:,[0,250,1000].index(lat)] if mode==0 else prev['parent' if mode==1 else 'dual'][:,[0,250,1000].index(lat)];known=b['known'][:,[0,250,1000].index(lat)] if mode==0 else prev[('parent' if mode==1 else 'dual')+'_known'][:,[0,250,1000].index(lat)];paired=trusted&known;attribution.append(dict(month=m,policy=policy,latency=lat,matched=int(paired.sum()),cash_equal=int((vv[paired]==old[paired]).sum()),delta_cents=int((vv[paired]-old[paired]).sum()),old_known=int(known.sum()),current_strict=int(trusted.sum())))
   print(m,policy,lat,'admitted',diag[15],'cash',round(vv.sum()/100,2),'late',diag[2],'gap',diag[3],'caprej',diag[13],'marginrej',diag[14],'h09',diag[10],'missing',diag[8],flush=True)
  np.savez_compressed(ROOT/f'execution_{m:02}.npz',fill_ordinal=f,correct_side=s,original_side=s0,fill_ms=e['fill_ms'],common=b['common'],oracle_covered=b['covered'],**save);pd.DataFrame(receipts).to_csv(ROOT/'stream_receipts.csv',index=False);pd.DataFrame(attribution).to_csv(ROOT/'prior_parity.csv',index=False);pd.concat(daily,ignore_index=True).to_csv(ROOT/'daily_raw.csv',index=False);print('MONTH_DONE',m,round(time.time()-t0,1),flush=True)
 print('ALL_DONE',round(time.time()-t0,1),flush=True)
if __name__=='__main__':main()
