from research import *
import subprocess
rng=np.random.default_rng(14001);monthly=pd.read_csv(O/'monthly.csv');qa=[];prefix=[];pairs=[];rows=[];books=[]
for m in range(1,10):
 a,x,ps,prior=load(m);q=np.memmap(f'/tmp/aovl2/raw/month{m:02}.bin',Q,'r');new=np.flatnonzero(a['pop']==3);old=np.flatnonzero(a['pop']!=3);assert np.unique(a['f'][new]).size==len(new);assert not np.intersect1d(a['f'][new],a['f'][old]).size
 for i in rng.choice(new,200,False):
  j=a['f'][i];assert q['t'][j-1]==a['dt'][i] and q['t'][j]==a['t'][i];k=np.searchsorted(q['t'],q['t'][j]+30000,side='right');v=int(k<len(q) and k>j+1 and np.diff(q['t'][j:k+1]).max(initial=0)<=2000);y=np.array([int((q['b'][j+1:k]-q['a'][j]-2).max(initial=-100000)),int((q['b'][j]-q['a'][j+1:k]-2).max(initial=-100000))]);assert v==a['valid'][i];assert not v or np.array_equal(y,a['y'][i]);qa.append(dict(month=m,ordinal=int(j),checks=3 if v else 1))
 cut=30000;path=T/f'qa{m}';subprocess.run([str(T/'scan'),f'/tmp/aovl13/m{m}.rows',f'/tmp/aovl2/raw/month{m:02}.bin',str(path),str(cut)],check=True,stdout=subprocess.DEVNULL);aa=np.fromfile(str(path)+'.rows',D);xx=np.fromfile(str(path)+'.feat','f4').reshape(-1,72);j=len(aa);fields=['dt','t','f','mask','pop','idx','pad'];assert np.array_equal(aa[fields],a[:j][fields]);assert np.array_equal(xx,x[:j]);prefix.append(dict(month=m,rows=j,checks=j*72));Path(str(path)+'.rows').unlink();Path(str(path)+'.feat').unlink()
 for mode,p in enumerate(ps):
  with np.load(O/f'decisions_{mode}_{m}.npz') as z:
   for k in z.files:
    if not k.endswith('_chosen'):continue
    name=k[:-7];o=np.where(np.unpackbits(z[k])[:len(a)],np.unpackbits(z[name+'_sell'])[:len(a)],-1).astype('i1');i=np.flatnonzero(o>=0);assert np.unique(a['f'][i]).size==len(i);assert (a['t'][i]-a['dt'][i]<=2000).all();ends=np.sort(a['t'][i]+30000);assert (np.arange(len(i))-np.searchsorted(ends,a['dt'][i],'left')).max(initial=0)<3
    if name not in ('R75_control','parent'):
     nn=i[a['pop'][i]==3];assert (((a['mask'][nn]>>(6*o[nn]))&63)>0).all();assert (o[i[p[i]>=0]]==p[i[p[i]>=0]]).all()
    g=stats(a,o,p);r=monthly[(monthly.month==m)&(monthly.schedule==mode)&(monthly.model==name)];assert len(r)==1;assert all(int(r[k].iloc[0])==v for k,v in g.items());assert hashlib.sha256(o.tobytes()).hexdigest()==r.digest.iloc[0];g.update(month=m,schedule=mode,model=name);rows.append(g)
    add=np.flatnonzero((p<0)&(o>=0));rem=np.flatnonzero((p>=0)&(o<0));av=a['valid'][add]>0;rv=a['valid'][rem]>0;ay=a['y'][add,o[add]][av];ry=a['y'][rem,p[rem]][rv];pairs.append(dict(month=m,schedule=mode,model=name,admitted=len(add),admitted_wins=int((ay>0).sum()),admitted_net=int(ay.sum(dtype='i8')),displaced=len(rem),displaced_wins=int((ry>0).sum()),displaced_net=int(ry.sum(dtype='i8')),net_delta=int(ay.sum(dtype='i8')-ry.sum(dtype='i8'))))
    if (mode==0 and name=='R81_sell') or (mode==1 and name=='R80_buy'):
     # Compact exact actual and best positive virtual records for newly admitted entries only.
     b=a[add];s=o[add];best=b['y'].argmax(1).astype('i1');good=(b['valid']>0)&(b['y'].max(1)>0);actual_exit=np.full(len(b),-1,'i4');perfect_exit=actual_exit.copy()
     for k2 in np.flatnonzero(b['valid']>0):
      j=b['f'][k2];u=np.searchsorted(q['t'],q['t'][j]+30000,'right');buy=q['b'][j+1:u]-q['a'][j]-2;sell=q['b'][j]-q['a'][j+1:u]-2;paths=[buy,sell];actual_exit[k2]=j+1+paths[s[k2]].argmax();perfect_exit[k2]=j+1+paths[best[k2]].argmax();assert paths[s[k2]].max()==b['y'][k2,s[k2]]
     np.savez_compressed(O/f'ledger_delta_{mode}_{m}.npz',entry=b['f'],dt=b['dt'],t=b['t'],direction=s,coverage=b['valid'],outcome=b['y'][np.arange(len(b)),s],exit_ordinal=actual_exit,perfect_entry=b['f'][good],perfect_direction=best[good],perfect_outcome=b['y'][good].max(1),perfect_exit_ordinal=perfect_exit[good]);books.append(dict(month=m,schedule=mode,actual=len(add),perfect=int(good.sum())))
 print('verified',m,flush=True)
assert len(rows)==180
pd.DataFrame(rows).to_csv(O/'verified_monthly.csv',index=False);pd.DataFrame(qa).to_csv(O/'scalar_qa.csv',index=False);pd.DataFrame(prefix).to_csv(O/'scanner_prefix_qa.csv',index=False);pd.DataFrame(pairs).to_csv(O/'replacement_monthly.csv',index=False);pd.DataFrame(books).to_csv(O/'book_receipt.csv',index=False)
d=pd.DataFrame(rows)
for name,t in [('all',d),('mar_sep',d[d.month>=3]),('jun_sep',d[d.month>=6])]:
 g=t.groupby(['schedule','model']).sum(numeric_only=True).drop(columns='month').reset_index();g['accuracy']=g.wins/g.trades;g['known_accuracy']=g.wins/g.strict;g['pf']=g.gross_profit/-g.gross_loss;g.to_csv(O/f'{name}.csv',index=False)
g=pd.DataFrame(pairs).groupby(['schedule','model']).sum(numeric_only=True).drop(columns='month');g.to_csv(O/'replacement_all.csv');print('scorecards',len(rows),'scalar',sum(r['checks'] for r in qa),'prefix',sum(r['checks'] for r in prefix),'books',sum(r['actual'] for r in books),sum(r['perfect'] for r in books))
