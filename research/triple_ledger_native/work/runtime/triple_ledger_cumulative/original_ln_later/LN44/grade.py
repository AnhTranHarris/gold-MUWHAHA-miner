import os,sys,pathlib,json
os.environ['OMP_NUM_THREADS']='3';os.environ['OPENBLAS_NUM_THREADS']='1'
P=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'LN43'))
from common import *
from export import export
import lightgbm as lgb
P=pathlib.Path(__file__).resolve().parent;W=P.parent/'raw';M=P/'models';O=np.dtype([('ord','<i8'),('age','<i8'),('request','<i8'),('mark','<i4'),('mae','<i4'),('status','<i4')]);names=['LN43','extension','recovery','joint'];rng=np.random.default_rng(4401)
def loadout(m):
 q,k,y,mp=load(m);a=np.fromfile(W/f'out44_{m:02}.bin',O).reshape(len(k),4);p=controls(y);old=np.fromfile(W/f'env{m:02}.bin',O).reshape(len(k),3)[:,0];assert np.array_equal(a[:,0],old),f'parent replay mismatch {m}'
 for j,name in enumerate(names):
  z=a[:,j];p[name]=dict(v=z['mark']/100.,age=z['age'],mae=z['mae']/100.,ord=z['ord'],status=z['status']==1)
 return q,k,y,mp,a,p
def masks(q,k,y,ii,block):
 t=q['t'][k['ord'][ii]-1];f=q['t'][k['ord'][ii]];g=(y['valid'][ii]==1)&(f-t<=2000);return g if block=='all' else g&(t%DAY>=120000)&(f%DAY<DAY-32000)&(t//DAY%5==(0 if block=='cal' else 1))
def summarize(rows,path):
 d=pd.DataFrame(rows);d.to_csv(P/(path+'_monthly.csv'),index=False);g=d.groupby(['source','block','policy']).sum(numeric_only=True).drop(columns='month');n=g.n
 for v in ['gross','oracle','mae']:g['mean_'+v]=g['sum_'+v]/n
 g['mean_net_after_fee']=g.mean_gross-FEE;g['positive_pct']=100*g.positive/n;g['loss200_pct']=100*g.loss200/n;g['mean_hold_s']=g.sum_age/n/1000;g['capture_ratio']=g.sum_capture/g.sum_oracle_positive;g['loss_regret']=g.sum_loss_regret/g.oracle_nonpositive;g['nonpositive_exit']=g.sum_exit_nonpositive/g.oracle_nonpositive;g.to_csv(P/(path+'_summary.csv'));return g
def psum(ports,path):
 d=pd.DataFrame(ports);d.to_csv(P/(path+'_monthly.csv'),index=False);g=d.groupby(['block','policy']).agg({**{c:'sum' for c in ['proposals','admitted','completed','busy_skipped','order_expired','deadline_failures','terminal_unresolved','full_path_unverified','gross','net','wins']},'booked_dd':'max'});g['mean_net']=g.net/g.completed;g.to_csv(P/(path+'_summary.csv'));return g
rows=[];ports=[];qa=[]
for m in range(1,10):
 q,k,y,mp,a,p=loadout(m);valid=y['valid']==1
 for j,name in enumerate(names):
  z=a[:,j];v=z['status']==1;en=k['ord'][v];ex=z['ord'][v];assert (ex>en).all() and (z['age'][v]<=30000).all();assert np.array_equal(z['age'][v],q['t'][ex]-q['t'][en]);assert np.array_equal(z['mark'][v],np.where(k['side'][v]==1,q['b'][ex]-q['a'][en],q['b'][en]-q['a'][ex]));assert (z['request'][v]<=q['t'][ex]).all();assert v[valid].all();assert (z['mark'][valid]<=y['best'][valid]).all()
  for i in rng.choice(np.flatnonzero(v),min(100,v.sum()),replace=False):
   e=k['ord'][i];f=z['ord'][i];vv=q['b'][e+1:f+1]-q['a'][e] if k['side'][i]==1 else q['b'][e]-q['a'][e+1:f+1];assert z['mae'][i]==min(int(q['b'][e]-q['a'][e]),int(vv.min()))
  qa.append(dict(month=m,policy=name,paths=len(k),timely=int(v.sum()),mae_checks=100))
 for src in ['LN41','LN42']:
  ii=mp[src]
  for name in ['event0']+names:
   z=p[name]
   for b in ['all','cal','diag']:
    j=ii[masks(q,k,y,ii,b)];rows.append(dict(month=m,source=src,block=b,policy=name,**metrics(y,z['v'],z['age'],z['mae'],z['status'],j)));r,_=portfolio(q,k,y,z,ii,b);ports.append(dict(month=m,block=b,policy=src+'_'+name,**r))
 print('grade month',m,flush=True)
pd.DataFrame(qa).to_csv(P/'qa.csv',index=False);g=summarize(rows,'exit');h=psum(ports,'portfolio');print(g.loc[('LN41','diag'),['mean_gross','loss200_pct','capture_ratio','loss_regret','mean_hold_s']],flush=True);print(h.loc['cal'][['completed','net','mean_net']],flush=True);print(h.loc['diag'][['completed','net','mean_net']],flush=True)
# Calibration ranking of new exit mechanisms on matched per-trade economics (not count suppression).
sel=g.loc[('LN41','cal')].loc[names[1:]].mean_gross.idxmax();print('selected new',sel,flush=True)
# paired lifecycle payoff fit on group 4; new exit heads did not train on group 4.
xs=[];ys=[]
for m in range(1,10):
 q,k,y,mp,a,p=loadout(m);z=p[sel];i=mp['LN41'];o=i^1;t=q['t'][k['ord'][i]-1];f=q['t'][k['ord'][i]];g=(t//DAY%5==4)&(t%DAY>=300000)&(f%DAY<DAY-32000)&(f-t<=2000)&(y['valid'][i]==1)&(y['valid'][o]==1)&z['status'][i]&z['status'][o];i=i[g];o=o[g];xs.append(y['entry'][i].copy());ys.append(np.clip(z['v'][o]-z['v'][i],-10,10))
x=np.concatenate(xs);v=np.concatenate(ys);b=lgb.train(dict(objective='regression',verbosity=-1,learning_rate=.08,num_leaves=19,min_data_in_leaf=180,max_bin=63,lambda_l2=30.,num_threads=3,seed=4401,force_col_wise=True),lgb.Dataset(x,label=v),num_boost_round=48);model=M/'pair.txt';b.save_model(str(model));export(model);print('entry fit',len(x),flush=True)
ports=[];rows=[];routes=[];all_ledgers={}
for m in range(1,10):
 q,k,y,mp,a,p=loadout(m);i=mp['LN41'];o=i^1;z=p[sel];s=b.predict(y['entry'][i],num_threads=3);cases={'LN43':(i,p['LN43']),'new_exit':(i,z)}
 for margin in [0.,.05,.15,.30]:cases[f'route_{margin:.2f}']=(np.where(s>margin,o,i),z)
 for name,(ii,z1) in cases.items():
  for block in ['all','cal','diag']:
   r,l=portfolio(q,k,y,z1,ii,block);ports.append(dict(month=m,block=block,policy=name,**r));j=ii[masks(q,k,y,ii,block)];rows.append(dict(month=m,source='LN41',block=block,policy=name,**metrics(y,z1['v'],z1['age'],z1['mae'],z1['status'],j)))
   if block=='all':all_ledgers[(m,name)]=l
 for block in ['cal','diag']:
  g=masks(q,k,y,i,block)&masks(q,k,y,o,block);v=z['v'][o]-z['v'][i];u=g&(v!=0);routes.append(dict(month=m,block=block,n=int(u.sum()),correct=int(((s[u]>0)==(v[u]>0)).sum()),mean_score=float(s[u].mean()),mean_actual=float(v[u].mean()),corr=float(np.corrcoef(s[u],v[u])[0,1])))
 print('router month',m,flush=True)
g=summarize(rows,'router_path');h=psum(ports,'router_portfolio');pd.DataFrame(routes).to_csv(P/'router_grade.csv',index=False);route=g.loc[('LN41','cal')].loc[[n for n in g.loc[('LN41','cal')].index if n.startswith('route_')]].mean_gross.idxmax();(P/'selection.json').write_text(json.dumps({'new_exit':sel,'new_route':route,'entry_fit_paths':len(x),'selection':'calibration per-path mean gross; portfolio separately graded'},indent=2));print('router',route,flush=True);print(g.loc[('LN41','diag'),['mean_gross','loss200_pct','capture_ratio','loss_regret','mean_hold_s']],flush=True);print(h.loc['diag'][['completed','net','mean_net']],flush=True);print(h.loc['all'][['completed','net','mean_net']],flush=True)
for m in range(1,10):
 for name in ['new_exit',route]:
  pd.DataFrame(all_ledgers[(m,name)],columns=['path_index','entry_ordinal','exit_ordinal','side','gross_usd_per_oz','timely','duration_ms','full_path_unverified']).to_csv(P/f'ledger_{name}_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':4})
