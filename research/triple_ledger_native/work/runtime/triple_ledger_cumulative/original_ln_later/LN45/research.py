import os,sys,pathlib,json,subprocess
os.environ['OMP_NUM_THREADS']='3';os.environ['OPENBLAS_NUM_THREADS']='1'
P=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'LN43'))
from common import *
from export import export
import lightgbm as lgb
from sklearn.metrics import roc_auc_score,log_loss
from scipy.stats import spearmanr
P=pathlib.Path(__file__).resolve().parent;W=P.parent/'raw';M=P/'models';M.mkdir(exist_ok=True)
O=np.dtype([('ord','<i8'),('age','<i8'),('request','<i8'),('mark','<i4'),('mae','<i4'),('status','<i4')])
xs=[];ds=[];marks=[];qa=[]
for m in range(1,10):
 q,k,y,mp=load(m);i=mp['LN41'];o=i^1;ord=k['ord'][i];side=k['side'][i];t=q['t'][ord-1];f=q['t'][ord];assert np.array_equal(k[i],np.fromfile(W/f'actkeys{m:02}.bin',K));assert len(np.unique(ord))==len(ord)
 a=np.fromfile(W/f'env{m:02}.bin',O).reshape(len(k),3)[:,0];old=np.fromfile(W/f'actx{m:02}.bin','<f4').reshape(-1,64);x=np.fromfile(W/f'seq45_{m:02}.bin','<f4').reshape(-1,264);assert np.array_equal(old,x[:,:64]);x=np.column_stack([x[:,:64],y['entry'][i],x[:,64:]]);assert np.isfinite(x).all()
 valid=(y['valid'][i]==1)&(y['valid'][o]==1)&(a['status'][i]==1)&(a['status'][o]==1)&(f-t<=2000)&(t%DAY>=3600000)&(f%DAY<DAY-32000)
 d={'month':np.full(len(i),m),'day':t//DAY,'index':i,'side':side,'time':t,'valid':valid,'orig':a['mark'][i]/100.,'opp':a['mark'][o]/100.}
 for h in [1,3,5]:
  e=np.maximum(ord+1,np.searchsorted(q['t'],f+1000*h,'left'));safe=np.minimum(e,len(q)-1);delta=side*((q['b'][safe]+q['a'][safe])-(q['b'][ord]+q['a'][ord]))/200.;good=(e<len(q))&(q['t'][safe]-f<=1000*h+500);d[f'dir{h}']=np.where(good,delta,np.nan)
 db=q['b'][ord-1]-q['b'][ord-2];da=q['a'][ord-1]-q['a'][ord-2];typ=np.where((db!=0)&(da==0),'bid_only',np.where((db==0)&(da!=0),'ask_only',np.where(db*da>0,'both_same',np.where(db*da<0,'opposed','unchanged'))));d['type']=typ;d['lastsign']=np.sign(side*(db+da));d['session']=(t%DAY//28800000).astype(int);d['spread']=q['a'][ord-1]-q['b'][ord-1];d['rate']=x[:,84+18+5*24]
 xs.append(x);ds.append(pd.DataFrame(d));qa.append(dict(month=m,proposals=len(i),old_features_exact=len(i),paired_valid=int(valid.sum())))
X=np.concatenate(xs);D=pd.concat(ds,ignore_index=True);pd.DataFrame(qa).to_csv(P/'source_qa.csv',index=False)
# Cycle I: forensic last-mark continuation following executable entry, not the already observed next quote.
for (m,typ,session),g in D[D.valid & (D.lastsign!=0)].groupby(['month','type','session']):
 for h in [1,3,5]:
  v=g[f'dir{h}']*g.lastsign;v=v[np.isfinite(v)&(v!=0)];marks.append(dict(month=m,type=typ,utc_8h=session,horizon=h,n=len(v),correct=int((v>0).sum()),sum_signed=float(v.sum())))
pd.DataFrame(marks).to_csv(P/'leadlag.csv',index=False)
print('loaded',X.shape,'eligible',int(D.valid.sum()),flush=True)
# Fixed walk-forward folds: train months <= cut, calibrate next, test following two.
# Fit separate economic heads and direction heads; no target-month information used for selecting thresholds.
features={'context':np.arange(84),'sequence':np.arange(84,284),'combined':np.arange(284)}
rows=[];ports=[];pathrows=[];sel=[];parity=[];predrows=[]
params=dict(verbosity=-1,learning_rate=.08,num_leaves=15,min_data_in_leaf=300,max_bin=31,lambda_l2=25.,num_threads=3,seed=4501,force_col_wise=True,feature_fraction=.8)
for cut in [2,4,6]:
 cal=cut+1; tests=[cut+2,cut+3];fit=(D.month<=cut)&D.valid;fitdir=fit&np.isfinite(D.dir3)&(D.dir3!=0);delta=(D.opp-D.orig).to_numpy();scores={};preds={};calmask=(D.month==cal)&D.valid
 for name,ix in features.items():
  for task,g,target in [('dir',fitdir,(D.dir3>0).astype(int).to_numpy()),('econ',fit,np.clip(delta,-10,10))]:
   p=M/f'fold{cut}_{name}_{task}.txt'
   if p.exists() and os.environ.get('LN45_RESUME')=='1': mod=lgb.Booster(model_file=str(p))
   else:
    mod=lgb.train(dict(params,objective='binary' if task=='dir' else 'regression'),lgb.Dataset(X[g][:,ix],label=target[g]),num_boost_round=32);mod.save_model(str(p));export(p)
   # only predict calibration/test rows; full vector for mask indexing
   b=(D.month>=cal)&(D.month<=tests[-1]);s=np.full(len(D),np.nan);s[b]=mod.predict(X[b][:,ix],num_threads=3);(preds if task=='dir' else scores)[name]=s
   gqa=np.flatnonzero(b)[:300];xx=np.ascontiguousarray(X[gqa][:,ix],dtype='<f4');r=subprocess.run([str(P.parent/'LN43/native_predict'),str(p.with_suffix('.forest')),str(len(ix))],input=xx.tobytes(),capture_output=True,check=True);native=np.fromstring(r.stdout.decode(),sep='\n');err=float(np.max(np.abs(native-s[gqa])));assert err<1e-10;parity.append(dict(fold=cut,model=name,task=task,n=len(gqa),maxerr=err))
 # Cycle III: explicit state-conditioned mixture: fit specialists on quote activity (past-only median threshold), plus global context.
 split=float(np.median(D.rate[fit]));sc=np.full(len(D),np.nan);b=(D.month>=cal)&(D.month<=tests[-1]);ix=features['combined']
 for regime in [False,True]:
  g=fit&((D.rate>split)==regime);p=M/f'fold{cut}_regime{int(regime)}_econ.txt'
  if p.exists() and os.environ.get('LN45_RESUME')=='1': mod=lgb.Booster(model_file=str(p))
  else:
   mod=lgb.train(dict(params,objective='regression'),lgb.Dataset(X[g][:,ix],label=np.clip(delta[g],-10,10)),num_boost_round=32);mod.save_model(str(p));export(p)
  h=b&((D.rate>split)==regime);sc[h]=mod.predict(X[h][:,ix],num_threads=3)
  gqa=np.flatnonzero(h)[:300];xx=np.ascontiguousarray(X[gqa][:,ix],dtype='<f4');r=subprocess.run([str(P.parent/'LN43/native_predict'),str(p.with_suffix('.forest')),str(len(ix))],input=xx.tobytes(),capture_output=True,check=True);err=float(np.max(np.abs(np.fromstring(r.stdout.decode(),sep='\n')-sc[gqa])));assert err<1e-10;parity.append(dict(fold=cut,model=f'regime{int(regime)}',task='econ',n=len(gqa),maxerr=err))
 scores['regime']=.5*sc+.5*scores['combined']
 # choose calibration threshold separately; include infinity (unchanged parent) to avoid forced flips
 policies={'LN43':np.zeros(len(D),bool)}
 for name,s in scores.items():
  margins=[0,.05,.15,.30,.50,float('inf')];g=calmask.to_numpy();av=[float(np.mean(np.where(s[g]>z,delta[g],0))) for z in margins];j=int(np.argmax(av));z=margins[j];policies[name]=s>z;sel.append(dict(fold=cut,cal_month=cal,model=name,margin=z,cal_increment=av[j],regime_rate_median=split))
 for m in tests:
  b=(D.month==m)&D.valid;g=b&np.isfinite(D.dir3)&(D.dir3!=0);yy=(D.dir3[g]>0).astype(int)
  for name,s in {'last_move':(D.lastsign.to_numpy()+1)/2,**preds}.items():
   a=s[g];rows.append(dict(fold=cut,month=m,model=name,n=len(a),auc=roc_auc_score(yy,a),accuracy=float(((a>.5)==yy).mean()),brier=float(np.mean((a-yy)**2)),positive_rate=float(yy.mean())))
  for name,s in scores.items():
   a=s[b];v=delta[b];rows.append(dict(fold=cut,month=m,model=name+'_econ',n=len(a),auc=roc_auc_score(v[v!=0]>0,a[v!=0]),accuracy=float(((a[v!=0]>0)==(v[v!=0]>0)).mean()),corr=float(np.corrcoef(a,v)[0,1]),mean_increment=float(np.mean(np.where(policies[name][b],v,0)))))
  q,k,y,mp=load(m);i=mp['LN41'];a=np.fromfile(W/f'env{m:02}.bin',O).reshape(len(k),3)[:,0];p=dict(v=a['mark']/100.,age=a['age'],mae=a['mae']/100.,ord=a['ord'],status=a['status']==1)
  for name,flip in policies.items():
   f=flip[D.month==m];ii=i^f.astype(int);j=ii[b[D.month==m]];r,_=portfolio(q,k,y,p,ii,'all');ports.append(dict(fold=cut,month=m,policy=name,flips=int(f.sum()),**r));pathrows.append(dict(fold=cut,month=m,policy=name,**metrics(y,p['v'],p['age'],p['mae'],p['status'],j)))
  for name,s in scores.items():
   g=D.month==m;predrows.append(pd.DataFrame(dict(month=m,index=D['index'][g],policy=name,score=s[g],flip=policies[name][g])))
 print('fold',cut,'complete',flush=True)
 pd.DataFrame(rows).to_csv(P/'directional_grade.csv',index=False);pd.DataFrame(ports).to_csv(P/'portfolio_monthly.csv',index=False);pd.DataFrame(pathrows).to_csv(P/'path_monthly.csv',index=False);pd.DataFrame(sel).to_csv(P/'selection.csv',index=False);pd.DataFrame(parity).to_csv(P/'native_parity.csv',index=False)
pd.concat(predrows).to_csv(P/'test_scores.csv.gz',index=False,compression={'method':'gzip','compresslevel':4})
print(pd.DataFrame(rows).groupby('model').apply(lambda g:np.average(g.auc,weights=g.n)).to_string(),flush=True)
print(pd.DataFrame(ports).groupby('policy')[['net','completed','flips','deadline_failures']].sum().to_string(),flush=True)
