"""Second cycle: fixed forward entry timestamps, paired economic direction contrast.
Use existing LN33 decisions as anchors, not ledger entries. No retrospective flips in grading.
"""
from develop import *
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
# use only relevant causal fields, no new minute phase fields. State contains both virtual directions.
def data(m):
 z=np.load(U/f'work/meta{m:02}.npz');t,f,y,p=[z[k] for k in ('t','f','ys','base')];sco=np.load(W/f'scores{m:02}.npz');c,d,prev,pred=[sco[k] for k in ('cal','diag','p','pred')];q=pd.read_csv(V/f'results/forward_1_{m:02}.csv.gz');ix=np.searchsorted(t,q.decision_time_msc.to_numpy());assert np.array_equal(t[ix],q.decision_time_msc);assert np.array_equal(f[ix],q.fill_time_msc)
 t,f,y,c,d,p,prev,pred=[x[ix] for x in (t,f,y,c,d,p,prev,pred)];s=q.side.to_numpy('i1');life=np.memmap(W/f'life{m:02}.bin','f4','r',shape=(len(z['t']),64))[ix];v=np.memmap(V/f'work/feat{m:02}.bin','f4','r',shape=(len(z['t']),96))[ix];g=np.memmap(U/f'work/geom{m:02}.bin','f4','r',shape=(len(z['t']),170))[ix][:,COLS];out=np.memmap(W/f'out{m:02}.bin','f4','r',shape=(len(z['t']),2,8))[ix];tr=(t//DAY%5>=2)&(t%DAY>=120000)&(f%DAY<DAY-32000);x=np.column_stack([p,prev,pred.reshape(-1,6),life,v,g,s]).astype('f4');return t,f,s,y,tr,c,d,x,out,prev
A=[];X=[];Y=[]
for m in range(5,10):
 t,f,s,y,tr,c,d,x,o,p=data(m);good=tr&np.isfinite(o).all((1,2));# same fill, same horizon, signed economic advantage of SELL relative BUY
 delta=(.25*np.clip(o[:,0,1]-o[:,1,1],-400,400)+.35*np.clip(o[:,0,3]-o[:,1,3],-400,400)+.40*np.clip(o[:,0,5]-o[:,1,5],-400,400))/100
 X.append(x[good]);Y.append(delta[good]);A.append((m,t,f,s,y,c,d,x,o,p));print('paired prep',m,int(good.sum()),flush=True)
x=np.concatenate(X);y=np.concatenate(Y);del X,Y
# fit deliberately small models to reduce sensitivity to high-dimensional in-sample fit
cfg=dict(objective='regression',learning_rate=.08,num_leaves=7,max_depth=3,min_data_in_leaf=400,max_bin=31,num_threads=4,verbosity=-1,seed=3434,lambda_l2=25,force_col_wise=True)
model=lgb.train(cfg,lgb.Dataset(x,label=y),num_boost_round=32);model.save_model(str(R/'paired_direction.txt'))
# regularized linear control, scaled training features, persisted in numeric arrays
lin=make_pipeline(StandardScaler(),Ridge(alpha=1000));lin.fit(x,y);sc=lin[0];reg=lin[1];np.savez(R/'paired_linear.npz',mean=sc.mean_,scale=sc.scale_,coef=reg.coef_,intercept=reg.intercept_)
print('paired fitted',len(x),x.shape[1],flush=True);del x,y
rows=[];streams={};cfgs={}
for mode in ('none','relative_tree','relative_linear','prior_economic'):
 for margin in ((0,) if mode=='none' else (.05,.12,.25,.50)):
  name=f'{mode}_{margin:g}';streams[name]=[];cfgs[name]=dict(mode=mode,margin=margin)
  for m,t,f,s,y,c,d,x,o,p in A:
   if mode=='none':new=s.copy()
   else:
    if mode=='relative_tree':pr=model.predict(x,num_threads=3)
    elif mode=='relative_linear':pr=lin.predict(x)
    else:pr=x[:,6]-x[:,9] # reward scores: x[:,4:10] -> BUY ledger, passage,reward, SELL ledger,passage,reward
    # change direction only when the predicted advantage over original exceeds margin.
    new=np.where(pr*s < -margin,-s,s).astype('i1')
   a=old.ref(m)
   for block,mask in [('all',np.ones(len(t),bool)),('cal',c),('diag',d)]:
    aa=a if block=='all' else a[(a[:,2]//DAY%5==(0 if block=='cal' else 1))&(a[:,2]%DAY>=120000)&(a[:,2]%DAY<DAY-32000)];ix=np.flatnonzero(mask);mp=old.match(f[ix],new[ix],aa);v=o[ix,(new[ix]<0).astype('i4')];valid=np.isfinite(v).all(1);v=v[valid];flips=(new[ix]!=s[ix]);rows.append(dict(policy=name,month=m,block=block,proposals=len(ix),matches=int((mp>=0).sum()),flips=int(flips.sum()),eligible=len(v),sum30=float(v[:,3].sum(dtype='f8')/100),sumbar=float(v[:,5].sum(dtype='f8')/100),win=int((v[:,4]==1).sum())))
   streams[name].append((m,t,f,new,a))
df=pd.DataFrame(rows);df.to_csv(R/'paired_monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['win_rate']=g.win/g.eligible;g.to_csv(R/'paired_summary.csv');cal=g.xs('cal',level='block');control=cal.loc['none_0'];feas=cal[cal.matches>=.99*control.matches];chosen=str(feas.meanbar.idxmax());print(g.loc[(slice(None),'all'),['matches','flips','mean30','meanbar','win_rate']].to_string(),flush=True);print(cal[['matches','flips','mean30','meanbar']].to_string(),flush=True);print('chosen',chosen,flush=True)
(R/'paired_settings.json').write_text(json.dumps(dict(training_rows=int(sum(len(y) for y in [])) if False else int(sum(np.sum((a[1]//DAY%5>=2)&(a[1]%DAY>=120000)&(a[2]%DAY<DAY-32000)&np.isfinite(a[-2]).all((1,2))) for a in A)),configs=cfgs,selected=chosen,criterion='best calibration barrier mean subject to >=99% of frozen LN33 match count',note='No-change control eligible; no mandatory promotion'),indent=2))
for name in set([chosen,'relative_tree_0.12']):
 for m,t,f,s,a in streams[name]:
  mp=old.match(f,s,a);pd.DataFrame(dict(decision_time_msc=t,fill_time_msc=f,side=s,target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'paired_{name}_{m:02}.csv.gz',index=False,compression='gzip')
