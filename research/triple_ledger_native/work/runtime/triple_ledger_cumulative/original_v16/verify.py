import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from research import load,counter,stats,grade,O,T
import numpy as np,pandas as pd,subprocess,hashlib
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);rng=np.random.default_rng(16123)
rows=[];sc=[];pref=[];cf=[];branch=[];books=[];stress=[];cohorts=[]
for m in range(1,10):
 a=load(m);q=np.memmap(T/f'raw/month0{m}.bin',Q,'r');v=a['y'][:,0]>0
 for i in rng.choice(len(v),500,replace=False):
  f=a['f'][i];k=np.searchsorted(q['t'],q['t'][f]+30000,'right');valid=k<len(q) and k>f+1 and np.diff(q['t'][f:k+1]).max(initial=0)<=2000;assert valid==v[i]
  if valid:
   b=q['b'][f+1:k]-q['a'][f]-2;s=q['b'][f]-q['a'][f+1:k]-2;assert np.array_equal(a['y'][i,1:],[b.max(),s.max(),f+1+b.argmax(),f+1+s.argmax()])
  sc.append(dict(month=m,ordinal=f,checks=5 if valid else 1))
 # Prefix features: strict prefix through the midpoint decision, including fill for final selected row.
 cut=len(v)//2;limit=int(a['f'][cut-1])+1
 subprocess.run([str(T/'scan'),str(T/f'raw/month0{m}.bin'),str(T/f'f{m}.bin'),str(T/'prefix_x.bin'),str(T/'prefix_y.bin'),str(limit)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);x=np.fromfile(T/'prefix_x.bin','f4').reshape(-1,140);assert np.array_equal(x,a['x'][:cut]);pref.append(dict(month=m,rows=cut,features=cut*140))
 for mode in (0,1):
  p=a['p'][:,mode];c,st=counter(a,p);offers=np.flatnonzero(p>=0);idx=rng.choice(np.flatnonzero((p<0)&(st>=0)&(a['t']-a['dt']<=2000)),min(100,((p<0)&(st>=0)&(a['t']-a['dt']<=2000)).sum()),replace=False)
  for i in idx:
   t=a['dt'][i];last=offers[np.searchsorted(a['dt'][offers],t,'left')-4 if np.searchsorted(a['dt'][offers],t,'left')>=4 else 0:np.searchsorted(offers,i,'left')];# independently reconstruct active previous reservations by selecting all parent offers before row, including equal-time prior rows
   pos=np.searchsorted(offers,i,'left');prev=offers[max(0,pos-4):pos];active=[int(a['t'][j])+30000 for j in prev if a['t'][j]+30000>=t];assert len(active)<3
   def simulate(res):
    out=np.zeros(4,'i8');res=list(res)
    for j in offers[pos:np.searchsorted(a['dt'][offers],t+90000,'right')]:
     res=[k for k in res if k>=a['dt'][j]]
     if len(res)>=3:continue
     res.append(int(a['t'][j])+30000);vv=v[j];y=int(a['y'][j,1+p[j]]);out+=np.array([y if vv else 0,int(vv and y>0),1,int(not vv)])
    return out
   oracle=simulate(active)-simulate(active+[int(a['t'][i])+30000]);assert np.array_equal(oracle,c[i]);cf.append(dict(month=m,schedule=mode,ordinal=int(a['f'][i]),state=int(st[i]),checks=4))
  with np.load(T/f'branch_{mode}_{m}.npz') as z:
   cost=z['cost'];st1=z['state'];chosen=z['chosen'];score=z['score'];th=z['th'];off=np.flatnonzero(chosen>=0);valid=(st1>=0)&(a['t']-a['dt']<=2000);ids=rng.choice(np.flatnonzero(valid),100,replace=False)
   def action(j,rs):
    nf=3-len(rs);rem=min(rs)-a['dt'][j] if rs else 0;state=6 if nf==3 else (nf-1)*3+(0 if rem<5000 else 1 if rem<15000 else 2)
    if p[j]>=0:return int(p[j])
    vals=[float(score[j,state,s])-th[s] if a['mask'][j,s] else -np.inf for s in (0,1)];return int(np.argmax(vals)) if max(vals)>0 else -1
   for i in ids:
    t=a['dt'][i];pos=np.searchsorted(off,i,'left');rs=[int(a['t'][j])+30000 for j in off[max(0,pos-4):pos] if a['t'][j]+30000>=t];assert len(rs)<3
    def simulate(res):
     out=np.zeros(4,'i8');res=list(res)
     for j in range(i+1,np.searchsorted(a['dt'],t+90000,'right')):
      res=[k for k in res if k>=a['dt'][j]]
      if len(res)>=3 or a['t'][j]-a['dt'][j]>2000:continue
      side=action(j,res)
      if side<0:continue
      res.append(int(a['t'][j])+30000);vv=v[j];y=int(a['y'][j,1+side]);out+=np.array([y if vv else 0,int(vv and y>0),1,int(not vv)])
     return out
    assert np.array_equal(simulate(rs)-simulate(rs+[int(a['t'][i])+30000]),cost[i]);branch.append(dict(month=m,schedule=mode,ordinal=int(a['f'][i]),checks=4))
   for state in range(7):
    for s in (0,1):
     for group in (0,1):
      j=valid&(st1==state)&((p<0) if group==0 else (p>=0));idx=np.flatnonzero(j);Y=a['y'][idx,1+s];vv=v[idx];net=np.where(vv,Y,0).astype('i8');win=vv&(Y>0);cohorts.append(dict(month=m,schedule=mode,side=s,state=state,parent_offer=group,n=len(idx),strict=int(vv.sum()),wins=int(win.sum()),net_cents=int(net.sum()),cost_cents=float(cost[idx,0].sum()),advantage_cents=float((net-cost[idx,0]).sum()),win_advantage=float((win.astype('i4')-cost[idx,1]).sum())))
  for prefix in ('decisions','policy_decisions'):
   with np.load(O/f'{prefix}_{mode}_{m}.npz') as z:
    assert np.array_equal(z['f'],a['f'])
    if prefix=='decisions':
     p0=np.where(np.unpackbits(z['parent_chosen'])[:len(v)],np.unpackbits(z['parent_sell'])[:len(v)],-1).astype('i1');assert np.array_equal(p,p0)
    for key in z.files:
     if not key.endswith('_chosen'):continue
     name=key[:-7];o=np.where(np.unpackbits(z[key])[:len(v)],np.unpackbits(z[name+'_sell'])[:len(v)],-1).astype('i1');i=np.flatnonzero(o>=0);e=np.sort(a['t'][i]+30000);assert (np.arange(len(i))-np.searchsorted(e,a['dt'][i],'left')).max(initial=0)<3;assert (a['t'][i]-a['dt'][i]<=2000).all();g=stats(a,o,p);g.update(month=m,schedule=mode,model=name,digest=hashlib.sha256(o.tobytes()).hexdigest());rows.append(g)
     strict=v[i];yy=a['y'][i,1+o[i]][strict];stress.append(dict(month=m,schedule=mode,model=name,trades=len(i),strict=int(strict.sum()),wins20=int((yy>20).sum()),net20=int((yy.astype('i8')-20).sum())))
     if name in ('R95_direct','R97_joint','R97_volume','R97_cash','R98_policy_value','R99_unified','R100_cooperative','R100_volume','R100_cash'):
      j=np.flatnonzero((o>=0)&((p<0)|(p!=o)));rem=np.flatnonzero((o<0)&(p>=0));s=o[j];vv=v[j];best=a['y'][j,1:3].argmax(1);good=vv&(a['y'][j,1:3].max(1)>0);b=j[good];np.savez_compressed(O/f'ledger_{name}_{mode}_{m}.npz',ordinal=a['f'][j],dt=a['dt'][j],t=a['t'][j],direction=s,coverage=vv,outcome=a['y'][j,1+s],exit_ordinal=a['y'][j,3+s],removed=a['f'][rem],perfect_ordinal=a['f'][b],perfect_direction=best[good],perfect_outcome=a['y'][b,1+best[good]],perfect_exit_ordinal=a['y'][b,3+best[good]]);books.append(dict(month=m,schedule=mode,model=name,actual=len(j),perfect=len(b),removed=len(rem)))
 print('QA month',m,flush=True)
d=pd.DataFrame(rows);old=pd.concat([pd.read_csv(O/'monthly.csv'),pd.read_csv(O/'policy_monthly.csv')],ignore_index=True);cols=list(d.columns);d=d.sort_values(['month','schedule','model']).reset_index(drop=True);old=old[cols].sort_values(['month','schedule','model']).reset_index(drop=True);pd.testing.assert_frame_equal(d,old,check_dtype=False);d.to_csv(O/'verified_monthly.csv',index=False)
for name,data in [('scalar_qa',sc),('prefix_qa',pref),('counter_qa',cf),('policy_counter_qa',branch),('capacity_cohorts',cohorts),('book_receipt',books),('stress_monthly',stress)]:pd.DataFrame(data).to_csv(O/f'{name}.csv',index=False)
nums=[c for c in d if c not in ['month','schedule','model','digest']]
for name,df in [('all',d),('jun_sep',d[d.month>=6]),('mar_sep',d[d.month>=3])]:
 a=df.groupby(['schedule','model'])[nums].sum().reset_index();a['accuracy']=100*a.wins/a.trades;a['strict_accuracy']=100*a.wins/a.strict;a['net_usd']=a.net_cents/100;a['profit_factor']=-a.gross_profit/a.gross_loss;a.to_csv(O/f'{name}.csv',index=False)
print('verified',len(d),'scorecards',flush=True)
