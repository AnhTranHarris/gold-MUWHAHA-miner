"""R40 quote-continuity reliability; R41 pairwise local economic preference; R42 joint fusion.
Unknown outcomes are not losses; coverage is separately forecast from causal quote history.
"""
from research import *
import lightgbm as lgb
import joblib
EX=['R40_coverage','R40_joint','R41_pairrank','R42_coop','R42_broad']
ET=[0,4,0,5,5]
def covfit():
 X=[];Y=[];rng=np.random.default_rng(402);rows=[]
 for m in range(1,10):
  a=np.fromfile(P/f'input{m}.bin',R);x=np.memmap(T/f'm{m}.cont','f4','r').reshape(-1,34);y=a['valid']>0;assert len(x)==len(y)
  if X:
   model=lgb.LGBMClassifier(n_estimators=60,num_leaves=15,learning_rate=.09,min_child_samples=100,n_jobs=2,verbosity=-1,random_state=402);model.fit(np.concatenate(X[-4:]),np.concatenate(Y[-4:]));p=model.predict_proba(x)[:,1].astype('f4');model.booster_.save_model(str(O/f'coverage_{m}.txt'))
  else:p=np.full(len(a),.87,'f4')
  p.tofile(T/f'm{m}.coverage');rows.append(dict(month=m,rows=len(a),prior_sample=sum(map(len,Y[-4:])),observed_rate=float(y.mean()),predicted_rate=float(p.mean()),brier=float(np.mean((p-y)**2)),constant_prior_brier=float(np.mean(((np.concatenate(Y[-4:]).mean() if Y else .87)-y)**2))))
  i=np.sort(rng.choice(len(a),min(24000,len(a)),replace=False));X.append(np.array(x[i]));Y.append(y[i]);print('coverage',m,flush=True)
 pd.DataFrame(rows).to_csv(O/'coverage_score.csv',index=False)
def pairfit(a,parent,base,z,rng,G,H):
 # Historical matched economic comparison at neighboring native candidates. Both must have strict coverage.
 v=a['valid']>0;t=a['dt'];elig=v&(a['t']+62000<t[-1]);selected=np.flatnonzero(elig&(parent>=0));selected=np.sort(rng.choice(selected,min(len(selected),18000),replace=False));lo=np.searchsorted(t,t[selected]-30000);hi=np.searchsorted(t,t[selected]+30000,side='right');j=lo+(rng.random(len(lo))*(hi-lo)).astype(int);k=elig[j]&(parent[j]<0)&(base[j]==parent[selected]);i=selected[k];j=j[k];s=parent[i];count=[]
 for side in (0,1):
  ix=i[s==side];jj=j[s==side];v1=a['y'][ix,side];v2=a['y'][jj,side];D=(z[jj]-z[ix]).astype('f8');target=.5*np.tanh((v2-v1)/100.)+.5*((v2>0).astype(int)-(v1>0).astype(int));G[side]+=D.T@D;H[side]+=D.T@target;count.append(len(ix))
 return count

def pack(a,b,base,z,coef,rank,cov):
 xx=scores(a,b,base,z,coef);x=xx[1];joint=xx[5];p=np.tanh(z@rank);out=[]
 for k in range(len(EX)):
  s=(joint if k in (1,3,4) else x).copy();sc=s[:,:2]
  if k in (0,1):sc*=.80+.20*cov[:,None]
  elif k==2:sc+=.10*p
  else:sc[:]=sc*(.82+.18*cov[:,None])+.075*p
  out.append(s)
 return out

def run2(mode):
 rng=np.random.default_rng(415+mode);G=H=None;prev=None;rec=[];cal=[];qa=[];pairs=[];seen=0
 for m in range(1,10):
  a,b,base,z,lab,ct=load(m,mode);n,D=z.shape;parent=b['side'].astype('i1');f=np.load(O/f'coeff_{mode}_{m}.npz');coef=f['native'],f['actual'],f['perfect'];cov=np.fromfile(T/f'm{m}.coverage','f4')
  if G is None:G=[np.zeros((D,D)) for _ in (0,1)];H=[np.zeros(D) for _ in (0,1)]
  rank=np.column_stack([fit(G[j],H[j]) for j in (0,1)]);np.savez_compressed(O/f'rank_{mode}_{m}.npz',rank=rank);x=pack(a,b,base,z,coef,rank,cov);arr={}
  if prev is not None:pa,pb,ps,pz,pp,pc=prev;px=pack(pa,pb,ps,pz,coef,rank,pc)
  for k,nm in enumerate(EX):
   typ=ET[k];th=np.nan
   if prev is None:o=parent.copy()
   else:
    th=calibrate(pa,ps,pp,px[k],typ,int((pp>=0).sum()*(1.025 if k==4 else 1.)));o=route(a,base,parent,x[k],th,typ)
    if m in (2,5,9):
     cap=4000;aa=a[:cap].copy();aa['y'][aa['t']+32000>aa['dt'][-1]]=999999;assert np.array_equal(o[:cap],route(aa,base[:cap],parent[:cap],x[k][:cap],th,typ));qa.append(dict(schedule=mode,month=m,model=nm,prefix_comparisons=cap))
   arr[nm]=o;cal.append(dict(schedule=mode,month=m,model=nm,threshold=th,prior_pairs=seen,trades=int((o>=0).sum())))
   r=grade(a,o,lab);r.update(schedule=mode,month=m,model=nm,new=int(((o>=0)&(parent<0)).sum()),removed=int(((parent>=0)&(o<0)).sum()));rec.append(r)
  out={};
  for nm,o in arr.items():out[nm+'_chosen']=np.packbits(o>=0);out[nm+'_sell']=np.packbits(o==1)
  np.savez_compressed(O/f'expanded_decisions_{mode}_{m}.npz',n=n,**out)
  co=pairfit(a,parent,base,z,rng,G,H);seen+=sum(co);pairs.append(dict(schedule=mode,month=m,buy_pairs=co[0],sell_pairs=co[1]));prev=(a,b,base,z,parent,cov)
  pd.DataFrame(rec).to_csv(O/f'expanded_monthly_{mode}.csv',index=False);pd.DataFrame(cal).to_csv(O/f'expanded_calibration_{mode}.csv',index=False);pd.DataFrame(qa).to_csv(O/f'expanded_qa_{mode}.csv',index=False);pd.DataFrame(pairs).to_csv(O/f'pair_training_{mode}.csv',index=False);print('expanded',mode,m,seen,flush=True)
if __name__=='__main__':
 if sys.argv[1]=='coverage':covfit()
 else:run2(int(sys.argv[1]))
