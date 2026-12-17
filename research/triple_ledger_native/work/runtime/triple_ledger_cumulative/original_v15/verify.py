from state_research import *
import subprocess,math
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);rng=np.random.default_rng(15900)
d=pd.concat([pd.read_csv(O/'monthly.csv'),pd.read_csv(O/'state_monthly.csv')],ignore_index=True);rows=[];checks=[];pre=[];costqa=[];replacement=[];context=[];book=[]
for m in range(1,10):
 a,x,z,ps,adv=load(m);q=np.memmap(f'/tmp/aovl2/raw/month{m:02}.bin',Q,'r');pfx=T/f'qa{m}.top';subprocess.run([str(T/'topology'),str(B/f'm{m}.rows'),f'/tmp/aovl2/raw/month{m:02}.bin',str(pfx),'30000'],check=True,stdout=subprocess.DEVNULL);top=np.fromfile(pfx,'f4').reshape(-1,84);assert np.array_equal(top,z[:len(top)]);pre.append(dict(month=m,rows=len(top),checks=84*len(top)));pfx.unlink()
 for i in rng.choice(len(a),200,False):
  j=int(a['f'][i]);assert q['t'][j-1]==a['dt'][i] and q['t'][j]==a['t'][i];k=np.searchsorted(q['t'],q['t'][j]+30000,'right');v=int(k<len(q) and k>j+1 and np.diff(q['t'][j:k+1]).max(initial=0)<=2000);assert v==a['valid'][i];Y=np.array([int((q['b'][j+1:k]-q['a'][j]-2).max(initial=-100000)),int((q['b'][j]-q['a'][j+1:k]-2).max(initial=-100000))]);assert not v or np.array_equal(Y,a['y'][i]);checks.append(dict(month=m,ordinal=j,checks=3 if v else 1))
 for mode,p in enumerate(ps):
  # Independent scalar counterfactual implementation over sorted active expiration multiset.
  co=ca(a,p);ix=np.flatnonzero(p>=0);ends=a['t'][ix]+30000;free,st=states(a,p);eligible0=(p<0)&(free>0)&(a['t']-a['dt']<=2000)&(a['dt']+125000<a['dt'][-1]);sample0=rng.choice(np.flatnonzero(eligible0),200,False)
  for i in sample0:
   n=np.searchsorted(ix,i);active=[int(e) for e in ends[:n][ends[:n]>=a['dt'][i]]];assert 3-len(active)==co[i,0];last=int(a['f'][ix[n-1]]) if n else -1
   if a['f'][i]==last:assert not co[i,1:].any();continue
   def replay(take):
    slots=active.copy();lf=last;cash=win=0
    if take:slots.append(int(a['t'][i]+30000));lf=int(a['f'][i]);
    for j in ix[n:]:
     if a['dt'][j]>a['dt'][i]+90000:break
     slots=[t for t in slots if t>=a['dt'][j]]
     if len(slots)>=3 or a['f'][j]==lf:continue
     slots.append(int(a['t'][j]+30000));lf=int(a['f'][j]);
     if a['valid'][j]:y=int(a['y'][j,p[j]]);cash+=y;win+=y>0
    return cash,win
   no=replay(False);yes=replay(True);assert np.array_equal(co[i,1:],np.array(no)-yes);costqa.append(dict(month=m,schedule=mode,ordinal=int(a['f'][i]),free=int(free[i]),cost_cents=int(no[0]-yes[0]),cost_wins=int(no[1]-yes[1])))
  for k in range(36):
   j=eligible0&(st==k)
   if j.any():context.append(dict(month=m,schedule=mode,state=k,free=k//12+1,release_bin=(k%12)//3,pressure=k%3,n=int(j.sum()),sum_cost_cents=int(co[j,1].sum(dtype='f8')),sum_cost_wins=int(co[j,2].sum(dtype='f8')),zero=int((co[j,1]==0).sum()),negative=int((co[j,1]<0).sum())))
  for path in [O/f'decisions_{mode}_{m}.npz',O/f'state_decisions_{mode}_{m}.npz']:
   with np.load(path) as zz:
    for key in zz.files:
     if not key.endswith('_chosen'):continue
     name=key[:-7];sel=np.unpackbits(zz[key])[:len(a)].astype(bool);ss=np.unpackbits(zz[name+'_sell'])[:len(a)];i=np.flatnonzero(sel);s=ss[i];o=np.where(sel,ss,-1).astype('i1');assert len(i)==np.unique(a['f'][i]).size;assert (a['t'][i]-a['dt'][i]<=2000).all();ends0=np.sort(a['t'][i]+30000);assert (np.arange(len(i))-np.searchsorted(ends0,a['dt'][i],'left')).max(initial=0)<3
     y=a['y'][i,s];v=a['valid'][i]>0;Y=y[v];r=d[(d.month==m)&(d.schedule==mode)&(d.model==name)];assert len(r)==1;assert int(r.trades.iloc[0])==len(i) and int(r.wins.iloc[0])==int((Y>0).sum()) and int(r.net_cents.iloc[0])==int(Y.sum(dtype='i8')) and int(r.strict.iloc[0])==int(v.sum());assert int(r.gross_profit.iloc[0])==int(Y[Y>0].sum(dtype='i8')) and int(r.gross_loss.iloc[0])==int(Y[Y<0].sum(dtype='i8'));assert hashlib.sha256(o.tobytes()).hexdigest()==r.digest.iloc[0]
     rows.append(r.iloc[0].to_dict());add=np.flatnonzero((p<0)&sel);rem=np.flatnonzero((p>=0)&~sel);chg=np.flatnonzero((p>=0)&sel&(o!=p));av=a['valid'][add]>0;rv=a['valid'][rem]>0;cv=a['valid'][chg]>0;ay=a['y'][add,o[add]][av];ry=a['y'][rem,p[rem]][rv];cy=a['y'][chg,o[chg]][cv];py=a['y'][chg,p[chg]][cv];delta=int(ay.sum(dtype='i8')-ry.sum(dtype='i8')+(cy-py).sum(dtype='i8'));parent=int(a['y'][ix,p[ix]][a['valid'][ix]>0].sum(dtype='i8'));assert delta==int(Y.sum(dtype='i8'))-parent;replacement.append(dict(month=m,schedule=mode,model=name,admitted=len(add),admitted_wins=int((ay>0).sum()),admitted_net=int(ay.sum(dtype='i8')),displaced=len(rem),displaced_wins=int((ry>0).sum()),displaced_net=int(ry.sum(dtype='i8')),changed=len(chg),direction_delta=int((cy-py).sum(dtype='i8')),net_delta=delta))
     if (mode==1 and name=='R87_failure') or (mode==0 and name=='R92_expanded'):
      # Only changed/admitted rows, not duplicated parent. Parent removed ordinals explicitly preserved.
      j=np.concatenate([add,chg]);bb=a[j];dd=o[j];valid=bb['valid']>0;best=bb['y'].argmax(1);good=valid&(bb['y'].max(1)>0);ex=np.full(len(j),-1,'i4');pex=ex.copy()
      for k in np.flatnonzero(valid):
       f=int(bb['f'][k]);end=np.searchsorted(q['t'],q['t'][f]+30000,'right');paths=[q['b'][f+1:end]-q['a'][f]-2,q['b'][f]-q['a'][f+1:end]-2];assert paths[dd[k]].max()==bb['y'][k,dd[k]];ex[k]=f+1+paths[dd[k]].argmax();pex[k]=f+1+paths[best[k]].argmax()
      np.savez_compressed(O/f'ledger_delta_{mode}_{m}.npz',entry=bb['f'],dt=bb['dt'],t=bb['t'],direction=dd,coverage=bb['valid'],outcome=bb['y'][np.arange(len(j)),dd],exit_ordinal=ex,removed=a['f'][rem],perfect_entry=bb['f'][good],perfect_direction=best[good],perfect_outcome=bb['y'][good].max(1),perfect_exit_ordinal=pex[good]);book.append(dict(month=m,schedule=mode,actual=len(j),perfect=int(good.sum()),removed=len(rem)))
 print('verified',m,flush=True)
assert len(rows)==252
r=pd.DataFrame(rows);r.to_csv(O/'verified_monthly.csv',index=False)
for name,t in [('all',r),('jun_sep',r[r.month>=6])]:
 g=t.groupby(['schedule','model']).sum(numeric_only=True).drop(columns='month').reset_index();g['accuracy']=g.wins/g.trades;g['known_accuracy']=g.wins/g.strict;g['pf']=g.gross_profit/-g.gross_loss;g.to_csv(O/f'{name}.csv',index=False)
for name,r in [('scalar_qa',checks),('topology_prefix_qa',pre),('counterfactual_qa',costqa),('replacement_monthly',replacement),('capacity_context_monthly',context),('book_receipt',book)]:pd.DataFrame(r).to_csv(O/f'{name}.csv',index=False)
pd.DataFrame(replacement).groupby(['schedule','model']).sum(numeric_only=True).drop(columns='month').to_csv(O/'replacement_all.csv');k=pd.DataFrame(context).groupby(['schedule','free']).sum(numeric_only=True);k['avg_cost_cents']=k.sum_cost_cents/k.n;k['avg_displaced_wins']=k.sum_cost_wins/k.n;k.to_csv(O/'capacity_context_summary.csv');print('scorecards',len(rows),'scalar',sum(r['checks'] for r in checks),'topology',sum(r['checks'] for r in pre),'counterfactual',len(costqa),'books',sum(r['actual'] for r in book),sum(r['perfect'] for r in book))
