from research import *
import subprocess
E=np.dtype([('time','<i8'),('id','<i8'),('side','i1')]);Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);rows=[];rng=np.random.default_rng(3509)
# Independent one-to-one native reference-ID verification; quote-path sample separately.
def scalar(q,i):
 t=int(q['t'][i]);b=int(q['b'][i]);a=int(q['a'][i]);last=t;best=[b-a,b-a];worst=best.copy();bar=[0,0];bp=[0,0];marks=[[],[]];hs=[3000,8000,15000,30000];h=0
 for j in range(i+1,len(q)):
  now=int(q['t'][j]);p=[int(q['b'][j])-a,b-int(q['a'][j])]
  if now-last>2000:return None
  last=now
  if now<=t+30000:
   for d in range(2):
    best[d]=max(best[d],p[d]);worst[d]=min(worst[d],p[d]);
    if bar[d]==0 and abs(p[d])>=100:bar[d]=1 if p[d]>0 else -1;bp[d]=p[d]
  while h<4 and now>=t+hs[h]:
   for d in range(2):marks[d].append(p[d])
   h+=1
  if h==4:return np.array([marks[d]+[bar[d],bp[d] if bar[d] else p[d],best[d],worst[d]] for d in range(2)],'f4')
 return None
for m in range(1,10):
 ref=pd.read_csv(W/f'ref{m:02}.csv').sort_values('entry_time_msc');a=np.empty(len(ref),E);a['time']=ref.entry_time_msc;a['side']=np.where(ref.side=='BUY',1,-1);a['id']=ref.original_row;a.tofile(W/'regrade_ref.bin');q=np.memmap(W/f'month{m:02}.bin',Q,'r');rr=read(m);ix=rng.choice(len(rr),size=500,replace=False);n=0
 for j in ix:
  i=np.searchsorted(q['t'],rr['t'][j],side='right');assert q['t'][i]==rr['fill'][j];v=scalar(q,i);expected=rr['y'][j];assert (v is None and np.isnan(expected).all()) or (v is not None and np.array_equal(v,expected));n+=1
 for f in R.glob(f'*_{m:02}.csv.gz'):
  p=pd.read_csv(f);v=np.empty(len(p),E);v['time']=p.fill_time_msc;v['side']=p.side;v['id']=0;v.tofile(W/'regrade_prop.bin');ids=np.frombuffer(subprocess.check_output([str(W/'regrade'),str(W/'regrade_ref.bin'),str(W/'regrade_prop.bin')]),'i8');assert np.array_equal(ids,p.target_id),f.name
  eligible=p.mark30_cents.notna();strict=eligible&(p.fill_time_msc-p.decision_time_msc<=2000);rows.append(dict(file=f.name,month=m,proposals=len(p),matches=int((ids>=0).sum()),eligible=int(eligible.sum()),eligible_with_fill_deadline=int(strict.sum()),strict_sum30=p.loc[strict,'mark30_cents'].sum()/100,strict_sumbar=p.loc[strict,'barrier_cents'].sum()/100,strict_barrier_wins=int((p.loc[strict,'barrier']>0).sum()),verified=True))
 print('CHECK',m,n,flush=True)
pd.DataFrame(rows).to_csv(R/'independent_regrade.csv',index=False)
print('verified',len(rows),'streams',sum(r['proposals'] for r in rows),'proposals, 4500 scalar paths')
