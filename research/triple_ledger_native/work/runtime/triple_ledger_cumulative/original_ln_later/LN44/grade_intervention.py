import os,sys,pathlib,json
os.environ['OMP_NUM_THREADS']='2';os.environ['OPENBLAS_NUM_THREADS']='1'
P=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'LN43'))
from common import *
P=pathlib.Path(__file__).resolve().parent;W=P.parent/'raw';O=np.dtype([('ord','<i8'),('age','<i8'),('request','<i8'),('mark','<i4'),('mae','<i4'),('status','<i4')]);names=['LN43','profit_early','loss_early','profit_extend','early_and_extend','profit_early_loss_rescue'];rng=np.random.default_rng(4402)
rows=[];ports=[];qa=[];ledgers={}
for m in range(1,10):
 q,k,y,mp=load(m);a=np.fromfile(W/f'live44_{m:02}.bin',O).reshape(len(k),6);old=np.fromfile(W/f'env{m:02}.bin',O).reshape(len(k),3)[:,0];assert np.array_equal(a[:,0],old),f'parent mismatch {m}';valid=y['valid']==1
 for j,name in enumerate(names):
  z=a[:,j];v=z['status']==1;en=k['ord'][v];ex=z['ord'][v];assert (ex>en).all() and (z['age'][v]<=30000).all();assert np.array_equal(z['age'][v],q['t'][ex]-q['t'][en]);assert np.array_equal(z['mark'][v],np.where(k['side'][v]==1,q['b'][ex]-q['a'][en],q['b'][en]-q['a'][ex]));assert (z['request'][v]<=q['t'][ex]).all();assert v[valid].all();assert (z['mark'][valid]<=y['best'][valid]).all()
  for i in rng.choice(np.flatnonzero(v),100,replace=False):
   e=k['ord'][i];f=z['ord'][i];vv=q['b'][e+1:f+1]-q['a'][e] if k['side'][i]==1 else q['b'][e]-q['a'][e+1:f+1];assert z['mae'][i]==min(int(q['b'][e]-q['a'][e]),int(vv.min()))
  qa.append(dict(month=m,policy=name,paths=len(k),timely=int(v.sum()),mae_checks=100,changed=int(np.count_nonzero(z!=old))))
  p=dict(v=z['mark']/100.,age=z['age'],mae=z['mae']/100.,ord=z['ord'],status=v)
  for src in ['LN41','LN42']:
   ii=mp[src];t=q['t'][k['ord'][ii]-1];f=q['t'][k['ord'][ii]];g=(y['valid'][ii]==1)&(f-t<=2000);emb=(t%DAY>=120000)&(f%DAY<DAY-32000)
   for block,mask in [('all',np.ones(len(ii),bool)),('cal',emb&(t//DAY%5==0)),('diag',emb&(t//DAY%5==1))]:
    i=ii[g&mask];rows.append(dict(month=m,source=src,block=block,policy=name,**metrics(y,p['v'],p['age'],p['mae'],p['status'],i)));r,l=portfolio(q,k,y,p,ii,block);ports.append(dict(month=m,block=block,policy=src+'_'+name,**r))
    if src=='LN41' and block=='all':ledgers[(m,name)]=l
 print('month',m,flush=True)
pd.DataFrame(qa).to_csv(P/'intervention_qa.csv',index=False);d=pd.DataFrame(rows);d.to_csv(P/'intervention_monthly.csv',index=False);g=d.groupby(['source','block','policy']).sum(numeric_only=True).drop(columns='month');n=g.n
for v in ['gross','oracle','mae']:g['mean_'+v]=g['sum_'+v]/n
g['mean_net_after_fee']=g.mean_gross-FEE;g['positive_pct']=100*g.positive/n;g['loss200_pct']=100*g.loss200/n;g['mean_hold_s']=g.sum_age/n/1000;g['capture_ratio']=g.sum_capture/g.sum_oracle_positive;g['loss_regret']=g.sum_loss_regret/g.oracle_nonpositive;g['nonpositive_exit']=g.sum_exit_nonpositive/g.oracle_nonpositive;g.to_csv(P/'intervention_summary.csv');print(g.loc[('LN41','cal'),['mean_gross','loss200_pct','capture_ratio','loss_regret','mean_hold_s']],flush=True);print(g.loc[('LN41','diag'),['mean_gross','loss200_pct','capture_ratio','loss_regret','mean_hold_s']],flush=True)
d=pd.DataFrame(ports);d.to_csv(P/'intervention_portfolio_monthly.csv',index=False);h=d.groupby(['block','policy']).agg({**{c:'sum' for c in ['proposals','admitted','completed','busy_skipped','order_expired','deadline_failures','terminal_unresolved','full_path_unverified','gross','net','wins']},'booked_dd':'max'});h['mean_net']=h.net/h.completed;h.to_csv(P/'intervention_portfolio_summary.csv');print(h.loc['diag'][['completed','net','mean_net']],flush=True);print(h.loc['all'][['completed','net','mean_net']],flush=True)
sel=g.loc[('LN41','cal')].loc[names[1:]].mean_gross.idxmax();(P/'intervention_selection.json').write_text(json.dumps({'candidate':sel,'criterion':'calibration matched mean gross'},indent=2));print('selected',sel,flush=True)
for m in range(1,10):
 pd.DataFrame(ledgers[(m,sel)],columns=['path_index','entry_ordinal','exit_ordinal','side','gross_usd_per_oz','timely','duration_ms','full_path_unverified']).to_csv(P/f'ledger_intervention_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':4})
