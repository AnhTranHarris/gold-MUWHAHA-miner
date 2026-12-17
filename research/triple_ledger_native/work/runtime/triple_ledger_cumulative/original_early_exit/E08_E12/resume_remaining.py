"""Resume new complete month blocks, separating cash from fresh-account work.
June cash receipts already exist and must not be repeated. Each new scenario has its own atomic checkpoint.
"""
from replay import *
from fit import fit
POL=[('control',0,0),('grid',9,0),('joint',9,1),('fib',9,2),('pressure',9,3),('dual_pressure',10,3)]
def atomic(df,path):
 p=path.with_suffix('.tmp');df.to_csv(p,index=False);p.replace(path)
for m in map(int,sys.argv[1:]):
 fit(m);q=qload(m);n=len(q);v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];z=dict(np.load(f'/tmp/whatif_v3/scores{m:02}.npz'));a=np.load(T/f'pred{m:02}.npz');off=a['off'];j=a['j'];bar=a['pred'];ee=np.load(f'/tmp/early_e01/early{m:02}.npz');assert np.array_equal(off,ee['off']) and np.array_equal(j,ee['j']);pr=ee['p2'];dates=pd.to_datetime(v['fill_ms'],unit='ms').strftime('%Y-%m-%d');cuts=np.r_[0,np.flatnonzero(dates[1:]!=dates[:-1])+1,len(f)]
 if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:
  nxt=qload(m+1);assert nxt['t'][0]-q['t'][-1]>31000;q=np.concatenate([q,nxt[:1]])
 for name,mode,k in POL:
  for lat in (0,250,1000):
   p=D/f'resume_cash_{m:02}_{name}_{lat}.csv';diff=D/f'diff_{m:02}_{name}_{lat}.npz';day=D/f'resume_daily_{m:02}_{name}_{lat}.csv'
   if p.exists() and diff.exists() and day.exists():continue
   b=v[f'hft07_hft09_{lat}'];bc=b[:,5]
   if m==6 and diff.exists():
    u=np.load(diff);assert len(u['i'])==0;o=b;cash=o[:,5];r=dict(scheduled=len(o),closed=int(o[:,14].sum()),wins=int((cash>0).sum()),losses=int((cash<0).sum()),gross_win=np.maximum(cash,0).sum()/100,gross_loss=np.minimum(cash,0).sum()/100,net=cash.sum()/100,early=0,late=int(o[:,7].sum()),receipt_only=True)
   else:
    o,r=run(q,n,f,s,z,off,j,pr,bar[:,k],mode,lat,0);assert r['quotes']==n and (name!='control' or np.array_equal(o[:,:15],b));cash=o[:,5];chg=np.flatnonzero((o[:,:15]!=b).any(1)|(o[:,15]>0));np.savez_compressed(diff,i=chg.astype('i4'),o=o[chg]);r['receipt_only']=False
   row0=dict(month=m,policy=name,latency=lat,**r,win_to_nonpositive=int(((bc>0)&(cash<=0)).sum()),loss_to_win=int(((bc<0)&(cash>0)).sum()),loss_reduced=int(((bc<0)&(cash>bc)).sum()),five_plus_lost=int(((bc>=500)&(cash<500)).sum()),five_plus_gained=int(((bc<500)&(cash>=500)).sum()));atomic(pd.DataFrame(dict(day=dates,closed=o[:,14],wins=cash>0,losses=cash<0,gross_win=np.maximum(cash,0)/100,gross_loss=np.minimum(cash,0)/100,net=cash/100,late=o[:,7])).groupby('day').sum().reset_index().assign(month=m,policy=name,latency=lat),day);atomic(pd.DataFrame([row0]),p)
  for lat in (0,1000):
   p=D/f'resume_fresh_{m:02}_{name}_{lat}.csv'
   if p.exists():continue
   fresh=[]
   for lo,hi in list(zip(cuts[:-1],cuts[1:]))+[(0,len(f))]:
    end=min(len(q),int(np.searchsorted(q['t'],q['t'][f[hi-1]]+31000,'right'))+1);_,r=run(q,n,f,s,z,off,j,pr,bar[:,k],mode,lat,1,lo,hi,int(f[lo]),end,100);fresh.append(dict(month=m,period='month' if lo==0 and hi==len(f) else 'day',key=dates[lo],policy=name,latency=lat,**r))
   atomic(pd.DataFrame(fresh),p)
   print('CHECKPOINT',m,name,lat,flush=True)
