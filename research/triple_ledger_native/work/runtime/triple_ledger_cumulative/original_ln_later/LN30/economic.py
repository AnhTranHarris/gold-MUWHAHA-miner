"""Train executable side-specific first-passage predictions from causal quote lookbacks.
Future paths are offline targets ONLY. No target IDs, future paths or source time schedules as inputs.
"""
from research import *
from path_study import paths
from sequence import Stream,OLD
from sklearn.metrics import roc_auc_score

def fit():
 rng=np.random.default_rng(3043);X=[];Y=[[],[]];Wg=[];stats=[]
 for m in M:
  z=np.load(W/f'train{m:02}.npz');size=len(z['t']);idx=rng.choice(size,size=min(30000,size),replace=False);x=np.memmap(W/f'train{m:02}.bin',dtype='f4',mode='r',shape=(size,F));q=np.memmap(Q/f'month{m:02}.bin',dtype=DT,mode='r');t=np.ascontiguousarray(q['t']);b=np.ascontiguousarray(q['b']);a=np.ascontiguousarray(q['a']);ix=np.searchsorted(t,z['f'][idx]);assert np.array_equal(t[ix],z['f'][idx]);p=[paths(t,b,a,ix,np.full(len(ix),s,'i1')) for s in (1,-1)];valid=np.isfinite(p[0]).all(1)&np.isfinite(p[1]).all(1);X.append(x[idx[valid]].copy());Wg.append(z['w'][idx[valid]]);ys=[(u[valid,3]==1).astype('i1') for u in p];Y[0].append(ys[0]);Y[1].append(ys[1]);stats.append(dict(month=m,rows=int(valid.sum()),buy_favorable=int(ys[0].sum()),sell_favorable=int(ys[1].sum())));print('economic sample',stats[-1],flush=True)
 x=np.concatenate(X);w=np.concatenate(Wg);base=dict(objective='binary',learning_rate=.1,num_leaves=31,max_depth=7,min_data_in_leaf=70,max_bin=63,num_threads=4,verbosity=-1,seed=3043,lambda_l2=4,deterministic=True,force_col_wise=True);t0=time.monotonic()
 for j,side in enumerate(('buy','sell')):
  y=np.concatenate(Y[j]);model=lgb.train(base,lgb.Dataset(x,label=y,weight=w),num_boost_round=40);model.save_model(str(R/f'economic_{side}.lgb'));print('economic fitted',side,len(y),time.monotonic()-t0,flush=True)
 pd.DataFrame(stats).to_csv(R/'economic_fit.csv',index=False)

def score(m):
 # Score common MIL union; no new permanent raw/feature cache. Native scanner streams prefix-only geometry.
 z=np.load(W/f'score_m_1000_{m:02}.npz');t=z['t'];f=z['f'];q=np.memmap(Q/f'month{m:02}.bin',dtype=DT,mode='r');ix=np.searchsorted(q['t'],t).astype('u4');assert np.array_equal(q['t'][ix],t);ids=W/f'eco_ids{m:02}.bin';ix.tofile(ids);models=[lgb.Booster(model_file=str(R/f'economic_{side}.lgb')) for side in ('buy','sell')];out=np.empty((len(t),2),'f4');t0=time.monotonic();p=subprocess.Popen([str(W/'fast'),str(Q/f'month{m:02}.bin'),str(ids)],stdout=subprocess.PIPE)
 for lo in range(0,len(t),60000):
  hi=min(lo+60000,len(t));buf=p.stdout.read((hi-lo)*F*4);assert len(buf)==(hi-lo)*F*4;x=np.frombuffer(buf,dtype='f4').reshape(-1,F)
  for j,model in enumerate(models):out[lo:hi,j]=model.predict(x,num_threads=4)
 assert p.wait()==0;ids.unlink();np.savez(W/f'economic{m:02}.npz',t=t,f=f,p=out);print('economic score',m,len(t),time.monotonic()-t0,flush=True)

def evaluate():
 D=[];drows=[]
 for m in range(5,10):
  z=np.load(W/f'economic{m:02}.npz');mils=np.load(W/f'score_m_1000_{m:02}.npz');t=z['t'];f=z['f'];a=ref(m);assert np.array_equal(t,mils['t']);e=z['p'];p=mils['p'];o=np.fromfile(P.parent/'LN29/work'/f'expert{m:02}.bin',OLD);j=np.searchsorted(t,o['t']);assert np.array_equal(t[j],o['t']);old=np.zeros_like(e);old[j]=o['q'];c=cal(t,f);ac=a[a[:,2]//DAY%5==0];D.append((m,t,f,e,p,old,a,c,ac))
  rng=np.random.default_rng(3043+m);sample=rng.choice(np.flatnonzero(c),size=min(12000,int(c.sum())),replace=False);q=np.memmap(Q/f'month{m:02}.bin',dtype=DT,mode='r');qt=np.ascontiguousarray(q['t']);b=np.ascontiguousarray(q['b']);aa=np.ascontiguousarray(q['a']);ix=np.searchsorted(qt,f[sample]);
  for j,side in enumerate((1,-1)):
   r=paths(qt,b,aa,ix,np.full(len(ix),side,'i1'));v=np.isfinite(r).all(1);y=r[v,3]==1;drows.append(dict(month=m,side=side,rows=int(v.sum()),base_rate=float(y.mean()),auc=roc_auc_score(y,e[sample[v],j])))
 pd.DataFrame(drows).to_csv(R/'economic_predictive_auc.csv',index=False)
 rows=[];best=None
 for mode,w in [('pure',0.),('mil',0.),('mil',.5),('mil',1.),('union',0.),('union',.5),('union',1.)]:
  A=[]
  for m,t,f,e,p,old,a,c,ac in D:
   if mode=='pure':v=e
   elif mode=='mil':v=p*(np.maximum(e,1e-5)/.2)**w
   else:v=np.maximum(p,old)*(np.maximum(e,1e-5)/.2)**w
   s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');q=v.max(1);A.append((m,t,f,q,s,a,c,ac))
  for cd in (500,1500,2500):
   lo=0.;hi=10.;cap=sum(len(x[7]) for x in A)
   for _ in range(24):
    th=(lo+hi)/2;n=sum(len(admit(t[c],q[c],th,cd)) for m,t,f,q,s,a,c,ac in A)
    if n>cap:lo=th
    else:hi=th
   h=0;total=0;num=0
   for m,t,f,q,s,a,c,ac in A:
    j=admit(t,q,hi,cd);jc=admit(t[c],q[c],hi,cd);mp=match(f[j],s[j],a);mc=match(f[c][jc],s[c][jc],ac);r=dict(mode=mode,weight=w,cd=cd,threshold=hi,month=m,ledger=len(a),proposals=len(j),correct=int((mp>=0).sum()),cal_proposals=len(jc),cal_correct=int((mc>=0).sum()));rows.append(r);h+=r['cal_correct'];total+=r['correct'];num+=r['proposals']
   if best is None or h>best[0]:best=(h,mode,w,cd,hi,total,num)
   print('economic policy',mode,w,cd,total,num,h,flush=True)
 pd.DataFrame(rows).to_csv(R/'economic_eval.csv',index=False);h,mode,w,cd,th,total,num=best
 for m,t,f,e,p,old,a,c,ac in D:
  v=e if mode=='pure' else (p if mode=='mil' else np.maximum(p,old))*(np.maximum(e,1e-5)/.2)**w;s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');q=v.max(1);j=admit(t,q,th,cd);mp=match(f[j],s[j],a);pd.DataFrame(dict(decision_time_msc=t[j],fill_time_msc=f[j],side=s[j],score=q[j],target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'proposals_econ_{m:02}.csv.gz',index=False,compression='gzip')
 (R/'economic_selected.json').write_text(json.dumps(dict(mode=mode,weight=w,cd=cd,threshold=th,correct=total,proposals=num,ledger=138106,cal_correct=h),indent=2));print('economic selected',best,flush=True)
if __name__=='__main__':
 if sys.argv[1]=='fit':fit()
 elif sys.argv[1]=='score':score(int(sys.argv[2]))
 else:evaluate()
