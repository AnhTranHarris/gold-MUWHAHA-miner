"""Third cycle: causal competing-risk economic heads, matched-capacity lifecycle ablation.
No retrospective direction edits. Training labels are win/loss/timeout only.
"""
from develop import *
from sklearn.metrics import log_loss
# Feature order: base 9, prior 2, LN33 2, spread 1, LN33 virtual 96, new lifecycle 64, geometry 69; last is side.
# Remove LN33 scores too in market control because they already encode the virtual state.
cols_market=np.r_[0:11,13:14,174:243,243]
cols_virtual=np.r_[0:12+2,14:174,174:243,243] # all 244, explicit comparable feature schema
cols_virtual=np.arange(244)
MODES={'market':cols_market,'lifecycle':cols_virtual}

def train():
 rng=np.random.default_rng(3450);xx=[];yy=[];ww=[]
 for m in range(5,10):
  t,f,y,tr,c,d,x,o,p=load(m);prob=np.where(y.any(1),.45,.13);ix=np.flatnonzero(tr&np.isfinite(o).all((1,2))&(rng.random(len(t))<prob));w=(1/prob[ix]).astype('f4')
  for s in range(2):xx.append(oriented(x[ix],s));yy.append((o[ix,s,4]+1).astype('i1'));ww.append(w)
  print('prepare',m,len(ix),flush=True);del x,o
 x=np.concatenate(xx);y=np.concatenate(yy);w=np.concatenate(ww);del xx,yy,ww
 cfg=dict(objective='multiclass',num_class=3,learning_rate=.07,num_leaves=15,max_depth=4,min_data_in_leaf=240,max_bin=31,num_threads=4,verbosity=-1,seed=3450,lambda_l2=20,force_col_wise=True)
 for n,col in MODES.items():
  mo=lgb.train(cfg,lgb.Dataset(x[:,col],label=y,weight=w),num_boost_round=32);mo.save_model(str(R/f'compete_{n}.txt'));print('fit',n,len(x),len(col),mo.num_trees(),flush=True)
 (R/'compete_fit.json').write_text(json.dumps(dict(rows=len(x),columns={n:col.tolist() for n,col in MODES.items()},class_order=['adverse_first','timeout','favorable_first'],rounds=32)))
def score():
 models={n:lgb.Booster(model_file=str(R/f'compete_{n}.txt')) for n in MODES};rows=[]
 for m in range(5,10):
  t,f,y,tr,c,d,x,o,p=load(m);pred={n:np.empty((len(t),2,3),'f4') for n in MODES}
  for n,col in MODES.items():
   for s in range(2):
    pred[n][:,s]=models[n].predict(oriented(x,s)[:,col],num_threads=4)
    for name,mask in [('cal',c),('diag',d)]:
     ix=mask&np.isfinite(o[:,s]).all(1);pr=pred[n][ix,s];lab=(o[ix,s,4]+1).astype('i1');rows.append(dict(month=m,model=n,side=s,block=name,n=len(lab),logloss=log_loss(lab,pr,labels=[0,1,2]),win_auc=roc_auc_score(lab==2,pr[:,2]),loss_auc=roc_auc_score(lab==0,pr[:,0]),value_corr=np.corrcoef(pr[:,2]-pr[:,0],o[ix,s,5])[0,1]))
  np.savez(W/f'compete{m:02}.npz',**pred);print('score',m,flush=True)
 pd.DataFrame(rows).to_csv(R/'compete_discrimination.csv',index=False)
def evaluate():
 A=[]
 for m in range(5,10):
  z=np.load(U/f'work/meta{m:02}.npz');s=np.load(W/f'scores{m:02}.npz');p=np.load(W/f'compete{m:02}.npz');t,f=z['t'],z['f'];o=np.memmap(W/f'out{m:02}.bin','f4','r',shape=(len(t),2,8));a=old.ref(m);d=pd.read_csv(V/f'results/forward_1_{m:02}.csv.gz');ix=np.searchsorted(t,d.decision_time_msc.to_numpy());assert np.array_equal(t[ix],d.decision_time_msc);A.append((m,t,f,a,s['cal'],s['diag'],s['p'],o,dict(p),ix,d.side.to_numpy('i1')))
 def target(a,block):return a if block=='all' else a[(a[:,2]//DAY%5==(0 if block=='cal' else 1))&(a[:,2]%DAY>=120000)&(a[:,2]%DAY<DAY-32000)]
 def grade(m,n,t,f,a,c,d,o,ix,s,rows):
  for block,mask in [('all',np.ones(len(t),bool)),('cal',c),('diag',d)]:
   k=ix[mask[ix]];mp=old.match(f[k],s[k],target(a,block));v=o[k,(s[k]<0).astype('i4')];g=np.isfinite(v).all(1);un=(mp[g]<0);v=v[g];rows.append(dict(policy=n,month=m,block=block,proposals=len(k),matches=int((mp>=0).sum()),eligible=len(v),sum30=float(v[:,3].sum(dtype='f8')/100),sumbar=float(v[:,5].sum(dtype='f8')/100),win=int((v[:,4]==1).sum()),loss=int((v[:,4]==-1).sum()),unmatched_eligible=int(un.sum()),unmatched_sumbar=float(v[un,5].sum(dtype='f8')/100),unmatched_sum30=float(v[un,3].sum(dtype='f8')/100)))
 p99=float(np.quantile(np.concatenate([p[c].ravel() for _,_,_,_,c,_,p,*_ in A]),.99));cap=sum(len(target(a,'cal')) for _,_,_,a,*_ in A);rows=[];configs={};streams={}
 for m,t,f,a,c,d,p,o,z,ix,side in A:
  s=np.ones(len(t),'i1');s[ix]=side;grade(m,'control',t,f,a,c,d,o,ix,s,rows)
 # timing/direction decoupled: timing via ledger and risk value, direction from posterior comparison with optional strong ledger confidence.
 for model in MODES:
  u=[z[model][:,:,2]-z[model][:,:,0] for m,t,f,a,c,d,p,o,z,ix,side in A]
  rr=np.concatenate([v[c].ravel() for (_,_,_,_,c,*_),v in zip(A,u)]);lo,hi=map(float,np.quantile(rr,[.05,.99]));
  for alpha in (.15,.35,.7,1.):
   name=f'{model}_joint_{alpha:g}';scores=[(1-alpha)*p/p99+alpha*np.clip((v-lo)/(hi-lo),0,2) for (_,_,_,_,_,_,p,*_),v in zip(A,u)];l=0.;h=max(float(s.max()) for s in scores)+1e-6
   for _ in range(22):
    th=(l+h)/2;num=sum(int(c[old.admit(t,v.max(1),th,1500)].sum()) for (_,t,_,_,c,*_),v in zip(A,scores));l,h=(th,h) if num>cap else (l,th)
   configs[name]=dict(model=model,weight=alpha,threshold=h,lo=lo,hi=hi,cooldown_ms=1500);streams[name]=[]
   for (m,t,f,a,c,d,p,o,z,ix,side),v in zip(A,scores):
    j=old.admit(t,v.max(1),h,1500);s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');grade(m,name,t,f,a,c,d,o,j,s,rows);streams[name].append((m,t,f,a,j,s))
  for margin in (.05,.1,.2):
   name=f'{model}_flip_{margin:g}';configs[name]=dict(model=model,margin=margin);streams[name]=[]
   for (m,t,f,a,c,d,p,o,z,ix,side),v in zip(A,u):
    s=np.ones(len(t),'i1');s[ix]=np.where((v[ix,0]-v[ix,1])*side < -margin,-side,side);grade(m,name,t,f,a,c,d,o,ix,s,rows);streams[name].append((m,t,f,a,ix,s))
 df=pd.DataFrame(rows);df.to_csv(R/'compete_monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['win_rate']=g.win/g.eligible;g['unmatched_mean30']=g.unmatched_sum30/g.unmatched_eligible;g['unmatched_meanbar']=g.unmatched_sumbar/g.unmatched_eligible;g.to_csv(R/'compete_summary.csv');cal=g.xs('cal',level='block');eligible=cal[cal.matches>=.95*cal.loc['control','matches']];chosen=str(eligible.meanbar.idxmax());print(g.loc[(slice(None),'all'),['proposals','matches','mean30','meanbar','win_rate','unmatched_mean30']].to_string(),flush=True);print('cal',cal[['matches','mean30','meanbar']].to_string(),flush=True);print('selected',chosen,flush=True)
 (R/'compete_settings.json').write_text(json.dumps(dict(parent99=p99,calibration_cap=cap,configs=configs,selected=chosen,selection='barrier mean on calibration subject to >=95% of control calibration matches'),indent=2))
 for n in set([chosen,'lifecycle_joint_0.7','lifecycle_joint_0.15','market_joint_0.15']):
  if n=='control':continue
  for m,t,f,a,ix,s in streams[n]:
   mp=old.match(f[ix],s[ix],a);pd.DataFrame(dict(decision_time_msc=t[ix],fill_time_msc=f[ix],side=s[ix],target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'compete_{n}_{m:02}.csv.gz',index=False,compression='gzip')
if __name__=='__main__':
 for cmd in sys.argv[1:]:{'fit':train,'score':score,'eval':evaluate}[cmd]()
