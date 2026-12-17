from study import *
D=156
def prep_ep(m):
 rng=np.random.default_rng(3101+m);q=np.memmap(Q/f'month{m:02}.bin',dtype=DT,mode='r');tq=q['t'];a=old.ref(m);rng.integers(1,len(q),len(a));
 if m<5:i,t,f=old.candidates(m,1000)
 else:
  z=np.load(W/f'meta{m:02}.npz');t,f=z['t'],z['f'];i=np.searchsorted(tq,t,side='right')-1
 ys=[];dist=[]
 for sign in (1,-1):
  r=a[a[:,4]==sign,2];j=np.searchsorted(r,f);dd=np.minimum(abs(f-r[np.maximum(j-1,0)]),abs(f-r[np.minimum(j,len(r)-1)]));ys.append(dd<=1000);dist.append(dd)
 y=np.column_stack(ys);near=np.minimum(*dist);cal=old.cal(t,f);pr=np.where(y.any(1),.45,np.where(near<=5000,.12,.012 if m<5 else .12));sel=np.flatnonzero((~cal)&(rng.random(len(t))<pr));orig=np.load(W/f'train{m:02}.npz');assert np.array_equal(y[sel],orig['y']);ids=W/f'epiids{m:02}.bin';(i if m>=5 else i[sel]).astype('u4').tofile(ids);out=W/f'episode{m:02}.bin'
 with open(out,'wb') as f0:subprocess.run([str(W/'episode'),str(Q/f'month{m:02}.bin'),str(ids)],stdout=f0,check=True)
 ids.unlink();n=len(i) if m>=5 else len(sel);assert out.stat().st_size==n*D*4;xx=np.memmap(out,dtype='f4',mode='r',shape=(n,D));np.save(W/f'episample{m:02}.npy',xx[sel] if m>=5 else xx);del xx
 if m<5:out.unlink()
 print('episode prep',m,n,len(sel),flush=True)
def fit_ep():
 xs=[];ys=[];ws=[]
 for m in range(1,10):
  z=np.load(W/f'train{m:02}.npz');e=np.load(W/f'episample{m:02}.npy');xs.append(np.column_stack([z['x'][:,MODES['no_grid']],e]));ys.append(z['y']);ws.append(z['w'])
 x=np.concatenate(xs);y=np.concatenate(ys);w=np.concatenate(ws);del xs,ys,ws
 cfg=dict(objective='binary',learning_rate=.13,num_leaves=48,min_data_in_leaf=100,max_bin=31,num_threads=4,verbosity=-1,seed=31,lambda_l2=5,feature_fraction=.9,force_col_wise=True)
 for name,cols in [('episode',np.arange(x.shape[1]-D,x.shape[1])),('joint',np.arange(x.shape[1]))]:
  for s in range(2):lgb.train(cfg,lgb.Dataset(x[:,cols],label=y[:,s],weight=w),num_boost_round=40).save_model(str(R/f'{name}{s}.txt'))
  print('fitted',name,len(x),len(cols),flush=True)
 del x,y,w
 for m in range(5,10):
  z=np.load(W/f'meta{m:02}.npz');n=len(z['t']);e=np.memmap(W/f'episode{m:02}.bin',dtype='f4',mode='r',shape=(n,D));x=np.memmap(W/f'geom{m:02}.bin',dtype='f4',mode='r',shape=(n,F));p=np.load(W/f'pred{m:02}.npz');out={k:p[k] for k in p.files};out.update({k:np.empty((n,2),'f4') for k in ('episode','joint')});mods={k:[lgb.Booster(model_file=str(R/f'{k}{s}.txt')) for s in range(2)] for k in ('episode','joint')}
  for lo in range(0,n,50000):
   hi=min(n,lo+50000);xx=np.column_stack([x[lo:hi][:,MODES['no_grid']],e[lo:hi]])
   for k in mods:
    ff=e[lo:hi] if k=='episode' else xx
    out[k][lo:hi]=np.column_stack([v.predict(ff,num_threads=4) for v in mods[k]])
  np.savez(W/f'pred_ep{m:02}.npz',**out);print('episode score',m,n,flush=True)
def eval_ep():
 from sklearn.metrics import roc_auc_score
 A=[];au=[];rows=[]
 for m in range(5,10):
  z=np.load(W/f'meta{m:02}.npz');a=old.ref(m);p=np.load(W/f'pred_ep{m:02}.npz');t,f,c,base,ys=[z[k] for k in ('t','f','cal','base','ys')];d={k:p[k] for k in ('episode','joint')};d['base']=base
  for k,v in d.items():au.append(dict(month=m,model=k,auc_buy=roc_auc_score(ys[c,0],v[c,0]),auc_sell=roc_auc_score(ys[c,1],v[c,1])))
  A.append((m,t,f,c,a,d))
 pd.DataFrame(au).to_csv(R/'episode_auc.csv',index=False);qs={k:np.quantile(np.concatenate([d[k][c].ravel() for _,_,_,c,_,d in A]),.99) for k in A[0][-1]};cap=sum((a[:,2]//DAY%5==0).sum() for _,_,_,_,a,_ in A)
 for mode,weight in [('base',0),('episode',1),('joint',1),('episode',.25),('joint',.25),('joint',.5)]:
  cd=1500;vs=[(1-weight)*d['base']/qs['base']+weight*d[mode]/qs[mode] for _,_,_,_,_,d in A];lo=0;hi=max(v.max() for v in vs)
  for _ in range(20):
   th=(lo+hi)/2;n=sum(len(old.admit(t[c],v[c].max(1),th,cd)) for (_,t,f,c,a,d),v in zip(A,vs));lo,hi=(th,hi) if n>cap else (lo,th)
  for (m,t,f,c,a,d),v in zip(A,vs):
   j=old.admit(t,v.max(1),hi,cd);s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');jc=old.admit(t[c],v[c].max(1),hi,cd);ac=a[a[:,2]//DAY%5==0];mp=old.match(f[j],s[j],a);mc=old.match(f[c][jc],s[c][jc],ac);rows.append(dict(mode=mode,weight=weight,month=m,threshold=hi,proposals=len(j),correct=int((mp>=0).sum()),cal_proposals=len(jc),cal_correct=int((mc>=0).sum())))
 df=pd.DataFrame(rows);df.to_csv(R/'episode_ablation.csv',index=False);g=df.groupby(['mode','weight'])[['proposals','correct','cal_proposals','cal_correct']].sum();print(g.to_string(),flush=True);z=g.drop(index='base',level=0).sort_values('cal_correct',ascending=False).iloc[0];mode,w=z.name;th=df[(df['mode']==mode)&(df.weight==w)].threshold.iloc[0];
 for m,t,f,c,a,d in A:
  v=(1-w)*d['base']/qs['base']+w*d[mode]/qs[mode];j=old.admit(t,v.max(1),th,1500);s=np.where(v[:,0]>=v[:,1],1,-1);mp=old.match(f[j],s[j],a);pd.DataFrame(dict(decision_time_msc=t[j],fill_time_msc=f[j],side=s[j],score=v[j].max(1),target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'episode_proposals{m:02}.csv.gz',index=False,compression='gzip')
 (R/'episode_selected.json').write_text(json.dumps(dict(mode=mode,weight=w,threshold=float(th),scale={k:float(v) for k,v in qs.items()},**{k:int(v) for k,v in z.items()})))
if __name__=='__main__':
 if sys.argv[1]=='prep':prep_ep(int(sys.argv[2]))
 elif sys.argv[1]=='fit':fit_ep()
 else:eval_ep()
