import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='3'
from common import *
import lightgbm as lgb,json, pathlib
from export import export
P=pathlib.Path(__file__).parent;W=P.parent/'raw';M=P/'models';O=np.dtype([('ord','<i8'),('age','<i8'),('request','<i8'),('mark','<i4'),('mae','<i4'),('status','<i4')]);names=['rescue','harvest','joint','joint_strict'];rng=np.random.default_rng(43)
def out(m,y):
 v=np.fromfile(W/f'evout{m:02}.bin',O).reshape(-1,4);assert len(v)==len(y);d=controls(y)
 for j,name in enumerate(names):
  z=v[:,j];d[name]=dict(v=z['mark']/100.,age=z['age'],mae=z['mae']/100.,ord=z['ord'],status=z['status']==1)
 return d
rows=[];dead=[];qa=[]
for m in range(1,10):
 q,k,y,mp=load(m);p=out(m,y);good=y['valid']==1;ref=pd.read_csv(P.parent/'LN42/results'/f'event_fixed_{m:02}.csv.gz');a=mp['LN41'];assert np.array_equal(k['ord'][a],ref.entry_ordinal) and np.array_equal(k['side'][a],ref.side)
 # Exact baseline comparisons for valid fills; archive records failure status separately
 old=(ref.status==1).values;assert np.array_equal(p['event0']['status'][a],old);assert np.array_equal(p['event0']['ord'][a[old]],ref.exit_ordinal.values[old]);assert np.array_equal(np.rint(p['event0']['v'][a[old]]*100).astype(int),ref.exit_cents.values[old])
 for name in names:
  z=p[name];j=np.flatnonzero(z['status']);en=k['ord'][j];ex=z['ord'][j];s=k['side'][j];assert (ex>en).all() and (z['age'][j]<=30000).all() and np.array_equal(q['t'][ex]-q['t'][en],z['age'][j]);assert np.array_equal(np.where(s==1,q['b'][ex]-q['a'][en],q['b'][en]-q['a'][ex]),np.rint(z['v'][j]*100));assert z['status'][good].all()
  for i in rng.choice(np.flatnonzero(good),min(150,int(good.sum())),replace=False):
   e=k['ord'][i];f=z['ord'][i];v=q['b'][e+1:f+1]-q['a'][e] if k['side'][i]==1 else q['b'][e]-q['a'][e+1:f+1];assert np.rint(z['mae'][i]*100)==min(int(q['b'][e]-q['a'][e]),int(v.min()))
  qa.append(dict(month=m,policy=name,paths=len(y),timely=int(z['status'].sum()),verified_complete=int(good.sum()),scalar_mae_checks=150,baseline_exact=len(a)))
 for src in ['LN41','LN42']:
  i=mp[src];t=mp[src+'_t'];f=q['t'][k['ord'][i]];g=(y['valid'][i]==1)&(f-t<=2000);emb=(t%DAY>=120000)&(f%DAY<DAY-32000)
  for name,z in p.items():
   for block,b in [('all',np.ones(len(i),bool)),('cal',emb&(t//DAY%5==0)),('diag',emb&(t//DAY%5==1))]:
    j=i[g&b];assert z['status'][j].all();assert (z['v'][j]<=y['best'][j]/100.+1e-9).all();rows.append(dict(month=m,source=src,block=block,policy=name,entries=int(b.sum()),**metrics(y,z['v'],z['age'],z['mae'],z['status'],j)))
   dead.append(dict(month=m,source=src,policy=name,entries=len(i),timely=int(z['status'][i].sum()),failures=int((~z['status'][i]).sum())))
 print('verified month',m,flush=True)
d=pd.DataFrame(rows);d.to_csv(P/'event_monthly.csv',index=False);g=d.groupby(['source','block','policy']).sum(numeric_only=True).drop(columns='month');n=g.n
for k in ['gross','oracle','mae']:g['mean_'+k]=g['sum_'+k]/n
g['mean_net_after_fee']=g.mean_gross-FEE;g['positive_pct']=100*g.positive/n;g['loss200_pct']=100*g.loss200/n;g['mean_hold_s']=g.sum_age/n/1000;g['capture_ratio']=g.sum_capture/g.sum_oracle_positive;g['loss_regret']=g.sum_loss_regret/g.oracle_nonpositive;g['nonpositive_exit']=g.sum_exit_nonpositive/g.oracle_nonpositive;g.to_csv(P/'event_summary.csv');pd.DataFrame(dead).to_csv(P/'event_deadline_all.csv',index=False);pd.DataFrame(qa).to_csv(P/'event_qa.csv',index=False)
cal=g.loc[('LN41','cal')];sel=cal.loc[names].mean_gross.idxmax();print('selected event',sel,flush=True);print(g.loc[('LN41','cal'),['n','mean_gross','loss200_pct','nonpositive_exit','capture_ratio','mean_hold_s']].to_string(),flush=True);print(g.loc[('LN41','diag'),['n','mean_gross','loss200_pct','nonpositive_exit','capture_ratio','mean_hold_s']].to_string(),flush=True)
# New independently refitted entry cooperation target uses event policy actual outcomes, not timer-policy targets.
xs=[];ys=[]
for m in range(1,10):
 q,k,y,mp=load(m);z=out(m,y)[sel];d=q['t'][k['ord']-1];f=q['t'][k['ord']];x=entry_features(k,y,mp);fit=(d//DAY%5>=2)&(d%DAY>=120000)&(f%DAY<DAY-32000)&(f-d<=2000)&(y['valid']==1)&z['status'];xs.append(x[fit]);ys.append(np.clip(z['v'][fit]-FEE,-10,10))
xx=np.concatenate(xs);yy=np.concatenate(ys);model=lgb.train(dict(objective='regression',verbosity=-1,learning_rate=.08,num_leaves=19,min_data_in_leaf=200,max_bin=63,lambda_l2=20.,num_threads=3,seed=432,force_col_wise=True),lgb.Dataset(xx,label=yy),num_boost_round=60);p=M/'event_entry.txt';model.save_model(str(p));export(p);print('entry refit',len(xx),flush=True)
ports=[];ledgers={};direction=[]
for m in range(1,10):
 q,k,y,mp=load(m);z=out(m,y);x=entry_features(k,y,mp);score=model.predict(x,num_threads=3);a=mp['LN41'];b=mp['LN42'];opp=a^1;contrast=score[opp]-score[a];base=np.unique(np.r_[a//2,b//2]);choice=base*2+(score[base*2+1]>score[base*2]);cases={'LN41_event0':(a,'event0'),'LN41_event1':(a,'event1'),'LN41_event2':(a,'event2'),'LN41_event3':(a,'event3'),'LN41_LN43':(a,sel),'LN42_LN43':(b,sel),'union_LN43':(choice,sel)}
 for mar in (.05,.15):cases[f'LN41_router_{mar:.2f}']=(np.where(contrast>mar,opp,a),sel)
 for name,(ii,pol) in cases.items():
  for block in ('all','cal','diag'):
   r,l=portfolio(q,k,y,z[pol],ii,block);ports.append(dict(month=m,block=block,policy=name,hold_policy=pol,**r))
   if block=='all':ledgers[(m,name)]=l
 t=q['t'][k['ord'][a]-1];f=q['t'][k['ord'][a]];g0=(t//DAY%5==1)&(t%DAY>=120000)&(f%DAY<DAY-32000)&(y['valid'][a]==1)&(y['valid'][opp]==1)&(f-t<=2000);diff=z[sel]['v'][opp]-z[sel]['v'][a];u=g0&(diff!=0);direction.append(dict(month=m,diag_pairs=int(u.sum()),correct=int(((contrast[u]>0)==(diff[u]>0)).sum()),flips=int((contrast[g0]>.05).sum()),corr=float(np.corrcoef(contrast[u],diff[u])[0,1])))
 print('portfolio month',m,flush=True)
d=pd.DataFrame(ports);d.to_csv(P/'event_portfolio_monthly.csv',index=False);pd.DataFrame(direction).to_csv(P/'event_entry_router_grade.csv',index=False);summary=d.groupby(['block','policy']).agg({**{c:'sum' for c in ['proposals','admitted','completed','busy_skipped','order_expired','deadline_failures','terminal_unresolved','full_path_unverified','gross','net','wins']},'booked_dd':'max'});summary['mean_net']=summary.net/summary.completed;summary['win_pct']=100*summary.wins/summary.completed;summary.to_csv(P/'event_portfolio_summary.csv');print(summary.loc['diag'].to_string(),flush=True);qcal=summary.loc['cal'];newnames=[n for n in qcal.index if 'event' not in n];win=qcal.loc[newnames].net.idxmax();print('integrated cal candidate',win,flush=True)
(P/'event_selection.json').write_text(json.dumps({'selected_new_event':sel,'integrated_calibration_candidate':win,'entry_router_fit_rows':len(xx),'fee_sensitivity_usd_per_1oz':FEE},indent=2))
for m in range(1,10):
 for name in ['LN41_LN43',win]:
  l=ledgers[(m,name)];pd.DataFrame(l,columns=['path_index','entry_ordinal','exit_ordinal','side','gross_usd_per_oz','timely','duration_ms','full_path_unverified']).to_csv(P/f'event_ledger_{name}_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':4})
