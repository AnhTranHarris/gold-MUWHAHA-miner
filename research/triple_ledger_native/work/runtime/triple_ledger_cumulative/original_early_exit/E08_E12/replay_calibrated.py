"""Checkpoint each complete scenario. Frozen rule, recalibrated forecast only."""
from replay import *
for m in map(int,sys.argv[1:]):
 q=qload(m);n=len(q);v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];z=dict(np.load(f'/tmp/whatif_v3/scores{m:02}.npz'));a=np.load(T/f'pred{m:02}.npz');off=a['off'];j=a['j'];bar=np.load(T/f'calibrated{m:02}.npz')['pred'];e=np.load(f'/tmp/early_e01/early{m:02}.npz');assert np.array_equal(off,e['off']) and np.array_equal(j,e['j']);pr=e['p2'];dates=pd.to_datetime(v['fill_ms'],unit='ms').strftime('%Y-%m-%d')
 if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:
  nxt=qload(m+1);assert nxt['t'][0]-q['t'][-1]>31000;q=np.concatenate([q,nxt[:1]])
 for name,mode in [('calibrated',9),('calibrated_dual',10)]:
  for lat in [0,250,1000]:
   p=D/f'calrun_{m:02}_{name}_{lat}.csv'
   if p.exists():continue
   o,r=run(q,n,f,s,z,off,j,pr,bar,mode,lat,0);b=v[f'hft07_hft09_{lat}'];cash=o[:,5];bc=b[:,5];chg=np.flatnonzero((o[:,:15]!=b).any(1)|(o[:,15]>0));np.savez_compressed(D/f'diff_{m:02}_{name}_{lat}.npz',i=chg.astype('i4'),o=o[chg]);pd.DataFrame([dict(month=m,policy=name,latency=lat,**r,win_to_nonpositive=int(((bc>0)&(cash<=0)).sum()),loss_to_win=int(((bc<0)&(cash>0)).sum()),loss_reduced=int(((bc<0)&(cash>bc)).sum()),five_plus_lost=int(((bc>=500)&(cash<500)).sum()),five_plus_gained=int(((bc<500)&(cash>=500)).sum()))]).to_csv(p,index=False);pd.DataFrame(dict(day=dates,closed=o[:,14],wins=cash>0,losses=cash<0,gross_win=np.maximum(cash,0)/100,gross_loss=np.minimum(cash,0)/100,net=cash/100,late=o[:,7])).groupby('day').sum().reset_index().assign(month=m,policy=name,latency=lat).to_csv(D/f'calday_{m:02}_{name}_{lat}.csv',index=False);print('CAL REPLAY',m,name,lat,r['net'],r['early'],r['corrective_records'],flush=True)
  # Fresh daily + monthly at nominal latency only in this bounded calibration ablation.
  p=D/f'calfresh_{m:02}_{name}.csv'
  if not p.exists():
   cuts=np.r_[0,np.flatnonzero(dates[1:]!=dates[:-1])+1,len(f)];fresh=[]
   for lo,hi in list(zip(cuts[:-1],cuts[1:]))+[(0,len(f))]:
    end=min(len(q),int(np.searchsorted(q['t'],q['t'][f[hi-1]]+31000,'right'))+1);_,r=run(q,n,f,s,z,off,j,pr,bar,mode,0,1,lo,hi,int(f[lo]),end,100);fresh.append(dict(month=m,period='month' if lo==0 and hi==len(f) else 'day',key=dates[lo],policy=name,latency=0,**r))
   pd.DataFrame(fresh).to_csv(p,index=False)
