"""Independent lifecycle transition clock, two-head event-specific learner, union competition."""
from develop import *
ED=np.dtype([('t','<i8'),('f','<i8'),('x','<f4',(76,)),('y','<f4',(2,8))]);A=[];X=[];Y=[];E=[];WGT=[];rng=np.random.default_rng(3455);receipts=[]
for m in range(5,10):
 e=np.memmap(W/f'event{m:02}.bin',ED,'r');t=e['t'].copy();f=e['f'].copy();a=old.ref(m);z=np.load(U/f'work/meta{m:02}.npz');bt,bf=z['t'],z['f'];assert np.all(np.diff(t)>0);k=np.searchsorted(bt,t);inside=(k<len(bt))&(bt[np.minimum(k,len(bt)-1)]==t);novel=~inside
 ys=[]
 for s in (1,-1):
  r=a[a[:,4]==s,2];j=np.searchsorted(r,f);dist=np.minimum(abs(f-r[np.maximum(j-1,0)]),abs(f-r[np.minimum(j,len(r)-1)]));ys.append(dist<=1000)
 y=np.column_stack(ys);interior=(t%DAY>=120000)&(f%DAY<DAY-32000);tr=(t//DAY%5>=2)&interior;c=(t//DAY%5==0)&interior;d=(t//DAY%5==1)&interior;pr=np.where(y.any(1),.9,.55);i=np.flatnonzero(tr&(rng.random(len(t))<pr));x=np.asarray(e['x']);o=np.asarray(e['y']);
 for s in range(2):X.append(oriented(x[i],s));Y.append(y[i,s]);E.append(o[i,s].copy());WGT.append((1/pr[i]).astype('f4'))
 # Retrospective reach at event fills, ignore direction. For a one-to-one ceiling use same matcher with side 1.
 aa=a.copy();aa[:,4]=1;reach=int((old.match(f,np.ones(len(f),'i1'),aa)>=0).sum());reach_base=int((old.match(bf,np.ones(len(bf),'i1'),aa)>=0).sum());union=np.unique(np.r_[bf,f]);reach_union=int((old.match(union,np.ones(len(union),'i1'),aa)>=0).sum());receipts.append(dict(month=m,events=len(t),new_timestamps=int(novel.sum()),timing_reach=reach,base_reach=reach_base,union_reach=reach_union,reference=len(a),confirmation=int((x[:,65]==0).sum()),direction_change=int((x[:,65]==1).sum()),exhaustion=int((x[:,65]==2).sum()),recovery=int((x[:,65]==3).sum())))
 A.append((m,e,a,c,d,y,novel));print(receipts[-1],flush=True)
pd.DataFrame(receipts).to_csv(R/'event_clock_coverage.csv',index=False)
x=np.concatenate(X);y=np.concatenate(Y);o=np.concatenate(E);w=np.concatenate(WGT);del X,Y,E,WGT;good=np.isfinite(o).all(1);cfg=dict(learning_rate=.09,num_leaves=15,max_depth=5,min_data_in_leaf=160,max_bin=31,num_threads=4,verbosity=-1,seed=3455,lambda_l2=20,force_col_wise=True)
models=[]
for name,mask,label,obj in [('event_ledger',np.ones(len(y),bool),y,'binary'),('event_reward',good,(.5*np.clip(o[:,3],-400,400)+.5*np.clip(o[:,5],-400,400))/100,'regression')]:
 mo=lgb.train(dict(cfg,objective=obj),lgb.Dataset(x[mask],label=label[mask],weight=w[mask]),num_boost_round=40);mo.save_model(str(R/f'{name}.txt'));models.append(mo);print('fit',name,int(mask.sum()),flush=True)
(R/'event_fit.json').write_text(json.dumps(dict(training_rows=len(y),economic_rows=int(good.sum()),features=x.shape[1])));del x,y,o,w
B=[];auc=[]
for m,e,a,c,d,y,novel in A:
 n=len(e);pr=np.empty((n,2,2),'f4')
 for s in range(2):
  x=oriented(e['x'],s)
  for j,mo in enumerate(models):pr[:,s,j]=mo.predict(x,num_threads=4)
  for block,k in [('cal',c),('diag',d)]:
   good=k&np.isfinite(e['y'][:,s]).all(1);auc.append(dict(month=m,side=s,block=block,ledger_auc=roc_auc_score(y[k,s],pr[k,s,0]),economic_corr=np.corrcoef(pr[good,s,1],e['y'][good,s,3])[0,1]))
 z=np.load(U/f'work/meta{m:02}.npz');s=np.load(W/f'scores{m:02}.npz');bt,bf=z['t'],z['f'];base=s['p'];bo=np.memmap(W/f'out{m:02}.bin','f4','r',shape=(len(bt),2,8));t=np.union1d(bt,e['t']);bi=np.searchsorted(t,bt);ei=np.searchsorted(t,e['t']);f=np.empty(len(t),'i8');f[bi]=bf;assert np.all(f[ei[~novel]]==e['f'][~novel]);f[ei]=e['f'];out=np.empty((len(t),2,8),'f4');out[bi]=bo;out[ei]=e['y'];p=np.zeros((len(t),2),'f4');p[bi]=base;ev=np.zeros((len(t),2,2),'f4');ev[ei]=pr;interior=(t%DAY>=120000)&(f%DAY<DAY-32000);cal=(t//DAY%5==0)&interior;di=(t//DAY%5==1)&interior;emask=np.zeros(len(t),bool);emask[ei]=True;nm=np.zeros(len(t),bool);nm[ei]=novel;B.append((m,t,f,a,p,ev,cal,di,out,emask,nm));print('score',m,len(t),flush=True)
pd.DataFrame(auc).to_csv(R/'event_clock_auc.csv',index=False)
p99=float(np.quantile(np.concatenate([p[c].ravel() for _,_,_,_,p,_,c,*_ in B]),.99));e99=float(np.quantile(np.concatenate([v[c&em,:,0].ravel() for _,_,_,_,_,v,c,_,_,em,_ in B]),.99));rr=np.concatenate([v[c&em,:,1].ravel() for _,_,_,_,_,v,c,_,_,em,_ in B]);rlo,rhi=map(float,np.quantile(rr,[.05,.99]));cap=sum(int(((a[:,2]//DAY%5==0)&(a[:,2]%DAY>=120000)&(a[:,2]%DAY<DAY-32000)).sum()) for _,_,_,a,*_ in B)
rows=[];cfgs={};streams={}
for name,w,scale in [('parent',0,0),('clock_ledger',0,1.),('clock_dual',.25,1.),('clock_dual_conservative',.25,.7),('clock_economic',1.,1.)]:
 sc=[];streams[name]=[]
 for m,t,f,a,p,v,c,d,o,em,nm in B:
  p1=p/p99;v1=(1-w)*v[:,:,0]/e99+w*np.clip((v[:,:,1]-rlo)/(rhi-rlo),0,2);v1[~em]=0;sc.append(np.maximum(p1,scale*v1))
 lo=0.;hi=max(float(v.max()) for v in sc)+1e-5
 for _ in range(22):
  th=(lo+hi)/2;num=sum(int(c[old.admit(t,v.max(1),th,1500)].sum()) for (_,t,_,_,_,_,c,*_),v in zip(B,sc));lo,hi=(th,hi) if num>cap else (lo,th)
 cfgs[name]=dict(economic_weight=w,event_scale=scale,threshold=hi)
 for (m,t,f,a,p,v,c,d,o,em,nm),v in zip(B,sc):
  ix=old.admit(t,v.max(1),hi,1500);s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');streams[name].append((m,t,f,a,ix,s));
  for block,mask in [('all',np.ones(len(t),bool)),('cal',c),('diag',d)]:
   k=ix[mask[ix]];aa=a if block=='all' else a[(a[:,2]//DAY%5==(0 if block=='cal' else 1))&(a[:,2]%DAY>=120000)&(a[:,2]%DAY<DAY-32000)];mp=old.match(f[k],s[k],aa);z=o[k,(s[k]<0).astype('i4')];g=np.isfinite(z).all(1);z=z[g];rows.append(dict(policy=name,month=m,block=block,proposals=len(k),matches=int((mp>=0).sum()),new_clock_proposals=int(nm[k].sum()),new_clock_matches=int((nm[k]&(mp>=0)).sum()),eligible=len(z),sum30=float(z[:,3].sum(dtype='f8')/100),sumbar=float(z[:,5].sum(dtype='f8')/100),win=int((z[:,4]==1).sum())))
 print('policy',name,flush=True)
df=pd.DataFrame(rows);df.to_csv(R/'event_clock_monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['win_rate']=g.win/g.eligible;g.to_csv(R/'event_clock_summary.csv');cal=g.xs('cal',level='block');selected=str(cal.matches.idxmax());print(g[['matches','proposals','new_clock_matches','new_clock_proposals','mean30','meanbar']].to_string(),flush=True);(R/'event_clock_settings.json').write_text(json.dumps(dict(normalization=dict(parent99=p99,event99=e99,reward_lo=rlo,reward_hi=rhi),cap=cap,configs=cfgs,selected=selected),indent=2));print('selected',selected,flush=True)
for n in set([selected,'clock_dual','clock_ledger']):
 for m,t,f,a,ix,s in streams[n]:
  mp=old.match(f[ix],s[ix],a);pd.DataFrame(dict(decision_time_msc=t[ix],fill_time_msc=f[ix],side=s[ix],target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'clock_{n}_{m:02}.csv.gz',index=False,compression='gzip')
