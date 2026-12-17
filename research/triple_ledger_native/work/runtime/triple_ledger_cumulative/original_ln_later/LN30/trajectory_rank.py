"""Raw multiscale trajectory discrimination. Grouping and labels are OFFLINE only.
The native observer receives market quotes and candidate ordinals, not ledger records.
"""
from research import *
from sequence import OLD
TF=144

def scan_x(m,ordinals):
 ids=W/f'traj_ids{m:02}.bin';ordinals.astype('u4').tofile(ids)
 z=subprocess.check_output([str(W/'trajectory'),str(Q/f'month{m:02}.bin'),str(ids)]);ids.unlink();x=np.frombuffer(z,dtype='f4').reshape(-1,TF);assert len(x)==len(ordinals);return x

def side_x(x,s):
 x=x.copy();x[:,0::6]*=s;x[:,1::6]*=s;return x

def fit():
 rng=np.random.default_rng(3045);X=[];Y=[];WG=[];RX=[];RY=[];G=[];st=[]
 for m in M:
  i,t,f=candidates(m,500);a=ref(m);u=assign(f,a);k,dist=near(f,a);mask=(t//DAY%5!=0)&(f//DAY%5!=0)&(t%DAY>=5000)&(f%DAY<DAY-5000)
  # Background-weighted occurrence objective, plus local one-target ranking objective.
  pr=np.where(u>=0,.30,np.where(dist<=4000,.10,.004));idx=np.flatnonzero(mask&(rng.random(len(t))<pr));counts=np.bincount(k[dist<=1000],minlength=len(a));x=scan_x(m,i[idx]);
  for s in (1,-1):
   h=(dist[idx]<=1000)&(a[k[idx],4]==s);X.append(side_x(x,s));Y.append(h.astype('i1'));WG.append((1/pr[idx]*np.where(h,1/np.maximum(counts[k[idx]],1),1)).astype('f4'))
  # Select up to 2200 distinct reference groups per month, all candidates within 4s, not overlapping groups.
  chosen=np.unique(u[(u>=0)&mask]);chosen=rng.choice(chosen,min(2200,len(chosen)),replace=False);chosen.sort();eligible=np.flatnonzero(mask&(dist<=4000)&np.isin(k,chosen));g=k[eligible];o=np.argsort(g,kind='stable');eligible=eligible[o];g=g[o];cuts=np.r_[0,np.flatnonzero(g[1:]!=g[:-1])+1,len(g)];ixs=[];sizes=[]
  for l,h in zip(cuts[:-1],cuts[1:]):
   zz=eligible[l:h];j=g[l]
   if len(zz)<2 or not np.any(u[zz]==j):continue
   ixs.extend(zz.tolist());sizes.append(2*len(zz))
  ix=np.array(ixs,'i8');x=scan_x(m,i[ix]);r=np.empty((2*len(x),TF),'f4');y=np.zeros(2*len(x),'i1');
  for j,s in enumerate((1,-1)):
   r[j::2]=side_x(x,s);y[j::2]=np.where(a[k[ix],4]==s,np.where(u[ix]==k[ix],2,np.where(dist[ix]<=1000,1,0)),0)
  RX.append(r);RY.append(y);G.extend(sizes);st.append(dict(month=m,global_rows=2*len(idx),rank_rows=len(y),groups=len(sizes)));print('trajectory sample',st[-1],flush=True)
 b=dict(learning_rate=.1,num_leaves=47,max_depth=8,min_data_in_leaf=60,max_bin=63,num_threads=4,verbosity=-1,seed=3045,lambda_l2=4,deterministic=True,force_col_wise=True)
 x=np.concatenate(X);del X;y=np.concatenate(Y);w=np.concatenate(WG);del Y,WG;g=lgb.train(dict(b,objective='binary'),lgb.Dataset(x,label=y,weight=w),num_boost_round=60);g.save_model(str(R/'trajectory_global.lgb'));del x,y,w,g
 x=np.concatenate(RX);del RX;y=np.concatenate(RY);assert sum(G)==len(y);r=lgb.train(dict(b,objective='lambdarank',metric='ndcg',label_gain=[0,1,3]),lgb.Dataset(x,label=y,group=G),num_boost_round=60);r.save_model(str(R/'trajectory_rank.lgb'));pd.DataFrame(st).to_csv(R/'trajectory_fit.csv',index=False);print('trajectory fit complete',flush=True)

def score(m):
 z=np.load(W/f'score_m_1000_{m:02}.npz');t=z['t'];f=z['f'];q=np.memmap(Q/f'month{m:02}.bin',dtype=DT,mode='r');i=np.searchsorted(q['t'],t).astype('u4');assert np.array_equal(q['t'][i],t);ids=W/f'traj_ids{m:02}.bin';i.tofile(ids);g=lgb.Booster(model_file=str(R/'trajectory_global.lgb'));r=lgb.Booster(model_file=str(R/'trajectory_rank.lgb'));out=np.empty((len(i),2,2),'f4');t0=time.monotonic();p=subprocess.Popen([str(W/'trajectory'),str(Q/f'month{m:02}.bin'),str(ids)],stdout=subprocess.PIPE)
 for lo in range(0,len(i),60000):
  hi=min(lo+60000,len(i));buf=p.stdout.read((hi-lo)*TF*4);assert len(buf)==(hi-lo)*TF*4;x=np.frombuffer(buf,dtype='f4').reshape(-1,TF)
  for j,s in enumerate((1,-1)):
   xx=side_x(x,s);out[lo:hi,j,0]=g.predict(xx,num_threads=4);out[lo:hi,j,1]=r.predict(xx,num_threads=4)
 assert p.wait()==0;ids.unlink();np.savez(W/f'trajectory{m:02}.npz',t=t,f=f,p=out);print('trajectory score',m,len(i),time.monotonic()-t0,flush=True)

def evaluate():
 D=[]
 for m in range(5,10):
  z=np.load(W/f'trajectory{m:02}.npz');t=z['t'];f=z['f'];p=z['p'];calib=np.load(W/f'calibrated{m:02}.npz')['p'][:,:,1].copy();a=ref(m);c=cal(t,f);ac=a[a[:,2]//DAY%5==0];D.append((m,t,f,p,calib,a,c,ac))
 rows=[];best=None
 for mode,w in [('direct',0.),('direct',.5),('direct',1.),('coop',0.),('coop',.25),('coop',.5),('coop',1.)]:
  A=[]
  for m,t,f,p,cp,a,c,ac in D:
   v=p[:,:,0]*np.exp(w*np.clip(p[:,:,1],-3,3)) if mode=='direct' else cp*np.exp(w*np.clip(p[:,:,1],-3,3));q=v.max(1);s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');A.append((m,t,f,q,s,a,c,ac))
  for cd in (1000,1500,2500):
   lo=0.;hi=10.;cap=sum(len(x[7]) for x in A)
   for _ in range(24):
    th=(lo+hi)/2;n=sum(len(admit(t[c],q[c],th,cd)) for m,t,f,q,s,a,c,ac in A)
    if n>cap:lo=th
    else:hi=th
   h=total=num=0
   for m,t,f,q,s,a,c,ac in A:
    j=admit(t,q,hi,cd);jc=admit(t[c],q[c],hi,cd);mp=match(f[j],s[j],a);mc=match(f[c][jc],s[c][jc],ac);r=dict(mode=mode,rank_weight=w,cd=cd,threshold=hi,month=m,ledger=len(a),proposals=len(j),correct=int((mp>=0).sum()),cal_proposals=len(jc),cal_correct=int((mc>=0).sum()));rows.append(r);h+=r['cal_correct'];total+=r['correct'];num+=r['proposals']
   if best is None or h>best[0]:best=(h,mode,w,cd,hi,total,num)
   print('trajectory policy',mode,w,cd,total,num,h,flush=True)
 pd.DataFrame(rows).to_csv(R/'trajectory_eval.csv',index=False);h,mode,w,cd,th,total,num=best
 for m,t,f,p,cp,a,c,ac in D:
  v=(p[:,:,0] if mode=='direct' else cp)*np.exp(w*np.clip(p[:,:,1],-3,3));q=v.max(1);s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');j=admit(t,q,th,cd);mp=match(f[j],s[j],a);pd.DataFrame(dict(decision_time_msc=t[j],fill_time_msc=f[j],side=s[j],score=q[j],target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'proposals_trajectory_{m:02}.csv.gz',index=False,compression='gzip')
 (R/'trajectory_selected.json').write_text(json.dumps(dict(mode=mode,weight=w,cd=cd,threshold=th,correct=total,proposals=num,ledger=138106,cal_correct=h),indent=2));print('trajectory selected',best,flush=True)
if __name__=='__main__':
 if sys.argv[1]=='fit':fit()
 elif sys.argv[1]=='score':score(int(sys.argv[2]))
 else:evaluate()
