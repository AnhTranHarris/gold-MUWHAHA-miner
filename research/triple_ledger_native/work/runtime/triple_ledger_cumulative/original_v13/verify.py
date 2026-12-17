from research import *
import subprocess
from collections import Counter
rng=np.random.default_rng(13001);score=pd.concat([pd.read_csv(O/'monthly.csv'),pd.read_csv(O/'formation_monthly.csv')],ignore_index=True);receipts=pd.concat([pd.read_csv(O/'decision_receipt.csv'),pd.read_csv(O/'formation_receipt.csv')]);rows=[];checks=[];pref=[];books=[];stresses=[];pairs=[]
for m in range(1,10):
 a,x,p=load(m);q=np.memmap(f'/tmp/aovl2/raw/month{m:02}.bin',Q,'r');new=np.flatnonzero(a['pop']==2);lab=np.fromfile(T/f'm{m}.neighbor','i4').reshape(-1,4,2)
 def oracle(j):
  if j<=0 or j>=len(q):return 0,np.array([-100000,-100000])
  k=np.searchsorted(q['t'],q['t'][j]+30000,side='right');v=int(k<len(q) and k>j+1 and np.diff(q['t'][j:k+1]).max(initial=0)<=2000);y=np.array([int((q['b'][j+1:k]-q['a'][j]-2).max(initial=-100000)),int((q['b'][j]-q['a'][j+1:k]-2).max(initial=-100000))]);return v,y
 for i in rng.choice(new,200,False):
  j=a['f'][i];v,y=oracle(j);assert v==a['valid'][i];assert not v or np.array_equal(y,a['y'][i]);k=np.searchsorted(new,i);n=0
  if v:
   for z,d in enumerate((-3000,-1000,1000,3000)):
    t=a['dt'][i]+d;f=np.searchsorted(q['t'],t)+1;expected=np.array([-1000000,-1000000]);
    if f>0 and f<len(q) and abs(q['t'][f-1]-t)<=1000 and q['t'][f]-q['t'][f-1]<=2000:
     v2,y2=oracle(f)
     if v2:expected=y2
    assert np.array_equal(expected,lab[k,z]);n+=1
  checks.append(dict(month=m,candidate=int(i),oracle_checks=3,neighbor_checks=2*n))
 # truncate quote stream at 30,000 observations, compare features and trigger identity, ignoring future labels.
 cut=30000;prefix=T/f'qa{m}';subprocess.run([str(T/'scan'),f'/tmp/aovl7/input{m}.bin',f'/tmp/aovl11/e{m}.events',f'/tmp/aovl2/raw/month{m:02}.bin',str(prefix),str(cut)],check=True,stdout=subprocess.DEVNULL);aa=np.fromfile(str(prefix)+'.rows',D);xx=np.fromfile(str(prefix)+'.feat','f4').reshape(-1,52);j=len(aa);assert np.array_equal(aa[['dt','t','f','mask','pop','idx']],a[:j][['dt','t','f','mask','pop','idx']]);assert np.array_equal(xx,x[:j]);pref.append(dict(month=m,rows=j,feature_checks=j*52));Path(str(prefix)+'.rows').unlink();Path(str(prefix)+'.feat').unlink()
 for mode in (0,1):
  for fn in (f'decisions_{mode}_{m}.npz',f'formation_decisions_{mode}_{m}.npz'):
   with np.load(O/fn) as z:
    for k in z.files:
     if not k.endswith('_chosen'):continue
     name=k[:-7];o=np.where(np.unpackbits(z[k])[:len(a)],np.unpackbits(z[name+'_sell'])[:len(a)],-1).astype('i1');assert np.all(np.isin(o,[-1,0,1]));idx=np.flatnonzero(o>=0);assert len(np.unique(a['f'][idx]))==len(idx);assert np.all(a['t'][idx]-a['dt'][idx]<=2000);ends=np.sort(a['t'][idx]+30000);assert (np.arange(len(idx))-np.searchsorted(ends,a['dt'][idx],side='left')).max(initial=0)<3;assert np.array_equal(o[(a['pop']!=2)&(o>=0)],p[mode][(a['pop']!=2)&(o>=0)]);j=idx[a['pop'][idx]==2];assert np.all(((a['mask'][j]>>(3*o[j]))&7)>0);g=stats(a,o);g.update(month=m,schedule=mode,model=name,parent_removed=int(((p[mode]>=0)&(o<0)).sum()),parent_retained=int(((p[mode]>=0)&(o>=0)).sum()));old=score[(score.month==m)&(score.schedule==mode)&(score.model==name)];assert len(old)==1;assert all(int(old[k].iloc[0])==v for k,v in g.items() if k not in ['model']);r=receipts[(receipts.month==m)&(receipts.schedule==mode)&(receipts.model==name)];assert len(r)==1 and r.sha256.iloc[0]==hashlib.sha256(o.tobytes()).hexdigest();rows.append(g)
     # preserved new-selected exact rows incl labels, for best volume and high-quality representatives.
     if name in ('R69_buy','R70_sell','R77_formation','R78_location','R79_location_cash','R75_volume'):
      ok=a['valid'][idx]>0;v=a['y'][idx,o[idx]][ok];stresses.append(dict(month=m,schedule=mode,model=name,trades=len(idx),days=len(np.unique(a['t'][idx]//86400000)),wins20=int((v>20).sum()),net20=int((v-20).sum(dtype='i8'))))
 print('verified',m,flush=True)
assert len(rows)==216,(len(rows));d=pd.DataFrame(rows);d.to_csv(O/'complete_monthly.csv',index=False);pd.DataFrame(checks).to_csv(O/'scalar_qa.csv',index=False);pd.DataFrame(pref).to_csv(O/'scanner_prefix_qa.csv',index=False);pd.DataFrame(stresses).to_csv(O/'stress_cost.csv',index=False)
for name,t in [('complete_all',d),('complete_mar_sep',d[d.month>=3]),('complete_jun_sep',d[d.month>=6])]:
 g=t.groupby(['schedule','model']).sum(numeric_only=True).drop(columns='month').reset_index();g['accuracy']=g.wins/g.trades;g['known_accuracy']=g.wins/g.strict;g['exclusive_accuracy']=g.exclusive_correct/g.exclusive;g['net_per_trade']=g.net_cents/g.trades/100;g['pf']=g.gross_profit_cents/-g.gross_loss_cents;g.to_csv(O/f'{name}.csv',index=False)
print('all verified',len(rows),sum(i['feature_checks'] for i in pref),sum(i['oracle_checks']+i['neighbor_checks'] for i in checks))
