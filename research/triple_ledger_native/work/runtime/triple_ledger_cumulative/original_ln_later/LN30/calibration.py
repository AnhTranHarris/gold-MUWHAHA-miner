"""Separate candidate population calibration, not a new structural specialist.
Fits local event probability on historical day block 1; block 0 selects global volume threshold.
No parent priority or phase quota; minute phase is tested only as a contextual ablation.
"""
from research import *
from sequence import OLD

def load(m):
 z=np.load(W/f'score_m_1000_{m:02}.npz');t=z['t'];f=z['f'];p=z['p'];e=np.load(W/f'economic{m:02}.npz')['p'];o=np.fromfile(P.parent/'LN29/work'/f'expert{m:02}.bin',OLD);j=np.searchsorted(t,o['t']);assert np.array_equal(t[j],o['t']);old=np.zeros_like(p);old[j]=o['q'];has=np.zeros(len(t),'f4');has[j]=1;return t,f,p,e,old,has,ref(m)

def features(t,p,e,old,has,ix,j,phase):
 a=t[ix];s=p[ix,j];o=p[ix,1-j];v=old[ix,j];w=old[ix,1-j];ep=e[ix,j];eo=e[ix,1-j];xs=[s,o,v,w,ep,eo,has[ix],s-o,v-w,ep-eo,np.maximum(s,v),np.maximum(o,w)]
 for dt in (500,1000,2000,5000,15000):
  k=np.searchsorted(t,a-dt,side='right')-1;ok=k>=0;k=np.maximum(k,0);q=p[k,j]*ok;r=old[k,j]*ok;z=e[k,j]*ok;xs.extend([s-q,v-r,ep-z,np.minimum((a-t[k])/1000.,60)])
 # Only context, never candidate-clock generation or fixed phase quota.
 hr=(a%DAY)/DAY;xs.extend([np.sin(2*np.pi*hr),np.cos(2*np.pi*hr)])
 if phase:
  ph=(a%60000)/60000.;xs.extend([np.sin(2*np.pi*ph),np.cos(2*np.pi*ph)])
 return np.ascontiguousarray(np.column_stack(xs),dtype='f4')

def fit():
 rng=np.random.default_rng(3044);X=[];Y=[];Wg=[];stats=[]
 for m in range(5,10):
  t,f,p,e,old,has,a=load(m);fit=(t//DAY%5==1)&(f//DAY%5==1)&(t%DAY>=5000)&(f%DAY<DAY-5000);k,dist=near(f,a);q=np.maximum(p.max(1),old.max(1));top=q>=np.quantile(q[fit],.85)
  for j,s in enumerate((1,-1)):
   z=np.flatnonzero(a[:,4]==s);k0,d=near(f,a[z]);gid=z[k0];h=d<=1000;cnt=np.bincount(gid[h],minlength=len(a));pr=np.where(h,1.,np.where(dist<=4000,.45,np.where(top,.20,.012)));ix=np.flatnonzero(fit&(rng.random(len(t))<pr));X.append(features(t,p,e,old,has,ix,j,True));Y.append(h[ix].astype('i1'));Wg.append((1/pr[ix]*np.where(h[ix],1/np.maximum(cnt[gid[ix]],1),1)).astype('f4'));stats.append(dict(month=m,side=s,rows=len(ix),positives=int(h[ix].sum())));print('cal fit',stats[-1],flush=True)
 x=np.concatenate(X);del X;y=np.concatenate(Y);w=np.concatenate(Wg);b=dict(objective='binary',learning_rate=.1,num_leaves=31,max_depth=7,min_data_in_leaf=50,max_bin=63,num_threads=4,verbosity=-1,seed=3044,lambda_l2=5,deterministic=True,force_col_wise=True)
 for phase in (False,True):
  mod=lgb.train(b,lgb.Dataset(x if phase else x[:,:-2],label=y,weight=w),num_boost_round=64);mod.save_model(str(R/f'calibration_phase{int(phase)}.lgb'))
 pd.DataFrame(stats).to_csv(R/'calibration_fit.csv',index=False)

def score(m):
 t,f,p,e,old,has,a=load(m);mods=[lgb.Booster(model_file=str(R/f'calibration_phase{ph}.lgb')) for ph in (0,1)];out=np.empty((len(t),2,2),'f4');t0=time.monotonic()
 for j in (0,1):
  for lo in range(0,len(t),60000):
   hi=min(lo+60000,len(t));x=features(t,p,e,old,has,np.arange(lo,hi),j,True)
   for k,mod in enumerate(mods):out[lo:hi,j,k]=mod.predict(x if k else x[:,:-2],num_threads=4)
 np.savez(W/f'calibrated{m:02}.npz',t=t,f=f,p=out);print('cal score',m,len(t),time.monotonic()-t0,flush=True)

def evaluate():
 D=[]
 for m in range(5,10):
  z=np.load(W/f'calibrated{m:02}.npz');t,f,p=z['t'],z['f'],z['p'];a=ref(m);c=cal(t,f);ac=a[a[:,2]//DAY%5==0];D.append((m,t,f,p,a,c,ac))
 rows=[];best=None
 for ph in (0,1):
  A=[]
  for m,t,f,p,a,c,ac in D:
   v=p[:,:,ph];q=v.max(1);s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');A.append((m,t,f,q,s,a,c,ac))
  for cd in (500,1000,1500,2500):
   lo=0.;hi=1.;cap=sum(len(x[7]) for x in A)
   for _ in range(24):
    th=(lo+hi)/2;n=sum(len(admit(t[c],q[c],th,cd)) for m,t,f,q,s,a,c,ac in A)
    if n>cap:lo=th
    else:hi=th
   h=total=num=0
   for m,t,f,q,s,a,c,ac in A:
    j=admit(t,q,hi,cd);jc=admit(t[c],q[c],hi,cd);mp=match(f[j],s[j],a);mc=match(f[c][jc],s[c][jc],ac);r=dict(phase=ph,cd=cd,threshold=hi,month=m,ledger=len(a),proposals=len(j),correct=int((mp>=0).sum()),cal_proposals=len(jc),cal_correct=int((mc>=0).sum()));rows.append(r);h+=r['cal_correct'];total+=r['correct'];num+=r['proposals']
   if best is None or h>best[0]:best=(h,ph,cd,hi,total,num)
   print('cal policy',ph,cd,total,num,h,flush=True)
 pd.DataFrame(rows).to_csv(R/'calibration_eval.csv',index=False);h,ph,cd,th,total,num=best
 for m,t,f,p,a,c,ac in D:
  v=p[:,:,ph];q=v.max(1);s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');j=admit(t,q,th,cd);mp=match(f[j],s[j],a);pd.DataFrame(dict(decision_time_msc=t[j],fill_time_msc=f[j],side=s[j],score=q[j],target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'proposals_cal_{m:02}.csv.gz',index=False,compression='gzip')
 (R/'calibration_selected.json').write_text(json.dumps(dict(phase=ph,cd=cd,threshold=th,correct=total,proposals=num,ledger=138106,cal_correct=h),indent=2));print('calibration selected',best,flush=True)
if __name__=='__main__':
 if sys.argv[1]=='fit':fit()
 elif sys.argv[1]=='score':score(int(sys.argv[2]))
 else:evaluate()
