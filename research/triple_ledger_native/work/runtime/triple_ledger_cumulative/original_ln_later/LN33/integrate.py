from run import *
import os,json
os.environ['OMP_NUM_THREADS']='3';os.environ['OPENBLAS_NUM_THREADS']='1'
import lightgbm as lgb,numba as nb
from sklearn.metrics import roc_auc_score
sys.path.insert(0,str(P.parent/'LN30_REMEDIATION'));import research as old
# Reuse the exact upstream feature definitions without executing its training driver.
src=(U/'uncertain_state.py').read_text();exec(src[src.index('@nb.njit'):src.index('A=[];rng')].replace('cache=True','cache=False'))
models=[lgb.Booster(model_file=str(U/f'results/uncertain{s}.txt')) for s in range(2)]
rng=np.random.default_rng(3302);A=[];xx=[];yy=[];ww=[]
for m in range(5,10):
 z=np.load(U/f'work/meta{m:02}.npz');t,f,p,y,c=[z[k] for k in ('t','f','base','ys','cal')];q=np.memmap(Q/f'month{m:02}.bin',dtype=DT,mode='r');qi=np.searchsorted(q['t'],t,side='right')-1;day=old.DAY
 base=np.column_stack([p,np.log(np.maximum(1e-9,p)),p[:,0]-p[:,1],np.sin(2*np.pi*(t%60000)/60000),np.cos(2*np.pi*(t%60000)/60000),np.sin(2*np.pi*(t%day)/day),np.cos(2*np.pi*(t%day)/day)]).astype('f4');state=features(t,p,q['b'][qi],q['a'][qi]);x=np.column_stack([base,state]);parent=np.column_stack([mo.predict(x,num_threads=3) for mo in models]).astype('f4');del x,state
 v=np.memmap(W/f'feat{m:02}.bin','f4','r',shape=(len(t),F));x=np.column_stack([base,parent,v]);pr=np.where(y.any(1),.65,.15);ix=(~c)&(rng.random(len(t))<pr);xx.append(x[ix]);yy.append(y[ix]);ww.append(1/pr[ix]);A.append((m,t,f,c,y,old.ref(m),parent,x));print('prepared',m,len(t),flush=True)
x=np.concatenate(xx);y=np.concatenate(yy);w=np.concatenate(ww);del xx,yy,ww
cfg=dict(objective='binary',learning_rate=.10,num_leaves=31,min_data_in_leaf=100,max_bin=63,num_threads=3,verbosity=-1,seed=3302,lambda_l2=6,force_col_wise=True)
new=[lgb.train(cfg,lgb.Dataset(x,label=y[:,s],weight=w),num_boost_round=40) for s in range(2)]
for s,mo in enumerate(new):mo.save_model(str(R/f'fixed{s}.txt'))
print('fit',len(x),x.shape[1],flush=True);del x,y,w
V=[];auc=[]
for m,t,f,c,y,a,p,x in A:
 v=np.column_stack([mo.predict(x,num_threads=3) for mo in new]).astype('f4');V.append((m,t,f,c,a,p,v));auc.append(dict(month=m,parent_buy=roc_auc_score(y[c,0],p[c,0]),parent_sell=roc_auc_score(y[c,1],p[c,1]),fixed_buy=roc_auc_score(y[c,0],v[c,0]),fixed_sell=roc_auc_score(y[c,1],v[c,1])));print('score',m,flush=True)
pd.DataFrame(auc).to_csv(R/'integrated_auc.csv',index=False)
cap=sum((a[:,2]//day%5==0).sum() for _,_,_,_,a,_,_ in V);ps=np.quantile(np.concatenate([p[c].ravel() for _,_,_,c,_,p,v in V]),.99);vs=np.quantile(np.concatenate([v[c].ravel() for _,_,_,c,_,p,v in V]),.99);rows=[]
for mix in (0.,.25,.5,1.):
 zz=[(1-mix)*p/ps+mix*v/vs for _,_,_,_,_,p,v in V];lo=0.;hi=max(z.max() for z in zz)
 for _ in range(22):
  th=(lo+hi)/2;n=sum(len(old.admit(t[c],z[c].max(1),th,1500)) for (_,t,f,c,a,p,v),z in zip(V,zz));lo,hi=(th,hi) if n>cap else (lo,th)
 for (m,t,f,c,a,p,v),z in zip(V,zz):
  j=old.admit(t,z.max(1),hi,1500);s=np.where(z[:,0]>=z[:,1],1,-1).astype('i1');jc=old.admit(t[c],z[c].max(1),hi,1500);ac=a[a[:,2]//day%5==0];mp=old.match(f[j],s[j],a);mc=old.match(f[c][jc],s[c][jc],ac);rows.append(dict(mix=mix,month=m,threshold=hi,proposals=len(j),correct=int((mp>=0).sum()),cal_proposals=len(jc),cal_correct=int((mc>=0).sum())))
  if mix in (0.,1.):pd.DataFrame(dict(decision_time_msc=t[j],fill_time_msc=f[j],side=s[j],score=z[j].max(1),target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'forward_{mix:g}_{m:02}.csv.gz',index=False,compression='gzip')
df=pd.DataFrame(rows);df.to_csv(R/'integrated.csv',index=False);print(df.groupby('mix')[['proposals','correct','cal_proposals','cal_correct']].sum().to_string(),flush=True);(R/'integrated_settings.json').write_text(json.dumps(dict(calibration_cap=int(cap),parent_scale=float(ps),fixed_scale=float(vs),cooldown_ms=1500,scored_rows=int(sum(len(a[1]) for a in A)),training_rows=274202)))
