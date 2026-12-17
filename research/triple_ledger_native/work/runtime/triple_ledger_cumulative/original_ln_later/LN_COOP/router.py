"""Exploratory causal router audit (not LN26). Specialists and all settings remain frozen.
Fit May 1-15, calibrate May 16-31. June-Sep diagnostic; no fitting or selection there.
At each source timestamp both side candidates are visible; prior support/contradiction is strictly past.
Next quote fill is used only in grading/labels, never features or runtime gating.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import json, sys, pathlib
import numpy as np,pandas as pd,numba as nb,lightgbm as lgb
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from forensics import P,Q,O,NAMES,context,target,match_detail,pairs,near

@nb.njit(cache=True)
def event_history(t,d,mask):
 # for each model & direction: prior timestamp, exponentially decayed 2s and 15s event counts
 last=np.full((6,2),-1,np.int64);a=np.zeros((6,2),np.float64);b=a.copy();out=np.zeros((len(t),47),np.float32)
 i=0;prev=-1
 while i<len(t):
  j=i+1
  while j<len(t) and t[j]==t[i]:j+=1
  now=t[i];dt=0 if prev<0 else now-prev
  a*=np.exp(-dt/2000.);b*=np.exp(-dt/15000.)
  cur=np.zeros((6,2),np.float64)
  for k in range(i,j):
   s=0 if d[k]>0 else 1
   for m in range(6):cur[m,s]=int((mask[k]>>m)&1)
  for k in range(i,j):
   s=0 if d[k]>0 else 1;opp=1-s
   # 12 current flags, 12 causal recencies, 12 past 2s activity, 6 past directional 15s contrast, 5 totals
   for m in range(6):
    out[k,m]=cur[m,s];out[k,6+m]=cur[m,opp]
    out[k,12+m]=0 if last[m,s]<0 else np.exp(-(now-last[m,s])/5000.)
    out[k,18+m]=0 if last[m,opp]<0 else np.exp(-(now-last[m,opp])/5000.)
    out[k,24+m]=np.log1p(a[m,s]);out[k,30+m]=np.log1p(a[m,opp]);out[k,36+m]=np.log1p(b[m,s])-np.log1p(b[m,opp])
   out[k,42]=cur[:,s].sum();out[k,43]=cur[:,opp].sum();out[k,44]=a[:,s].sum();out[k,45]=a[:,opp].sum();out[k,46]=out[k,42]-out[k,43]
  for m in range(6):
   for s in range(2):
    if cur[m,s]>0:last[m,s]=now;a[m,s]+=1;b[m,s]+=1
  prev=now;i=j
 return out

FEATURES=[f'now_same_{n}' for n in NAMES]+[f'now_opp_{n}' for n in NAMES]+[f'past_recency_same_{n}' for n in NAMES]+[f'past_recency_opp_{n}' for n in NAMES]+[f'past2s_same_{n}' for n in NAMES]+[f'past2s_opp_{n}' for n in NAMES]+[f'past15s_signed_{n}' for n in NAMES]+['support','opposition','past_same','past_opposite','vote_margin']+['side','phase_sin','phase_cos','phase_frac','clock_sin','clock_cos','range_log','signed_eff','abs_eff','quotes_log','spread']

def prepare(m):
 f=O/f'events_{m:02}.npz'
 if f.exists():
  with np.load(f) as z:return {k:z[k] for k in z.files}
 a,_=target(m);d=pd.read_csv(O/f'proposals_{m:02}.csv.gz',usecols=['decision_time_msc','fill_time_msc','side','model']);d['bit']=d.model.map({n:1<<i for i,n in enumerate(NAMES)})
 # input model emits at most one same-side decision per time; dedup by decision+side; assert fill consistency
 assert not d.duplicated(['decision_time_msc','side','model']).any()
 g=d.groupby(['decision_time_msc','side'],sort=True).agg(fill=('fill_time_msc','first'),fill_min=('fill_time_msc','min'),fill_max=('fill_time_msc','max'),mask=('bit','sum')).reset_index();assert (g.fill_min==g.fill_max).all()
 t=g.decision_time_msc.to_numpy('i8');fill=g.fill.to_numpy('i8');side=g.side.to_numpy('i8');mask=g['mask'].to_numpy('i8');assert (t<fill).all() and (np.diff(fill)>=0).all()
 X=event_history(t,side,mask);c=context(m,t);phase=(t%60000)/60000.;clock=(t%86400000)/86400000.
 X=np.column_stack([X,side,np.sin(2*np.pi*phase),np.cos(2*np.pi*phase),phase,np.sin(2*np.pi*clock),np.cos(2*np.pi*clock),np.log1p(c[:,0]),c[:,1]*side,np.abs(c[:,1]),np.log1p(c[:,2]),c[:,3]]).astype('f4');assert X.shape[1]==len(FEATURES) and np.isfinite(X).all()
 # Target is independent side/time match eligibility; a multiple-eligible event is not individually a trade.
 y=np.zeros(len(t),np.int8);tim=np.zeros(len(t),np.int8)
 for s in [1,-1]:ix=side==s;y[ix]=near(fill[ix],a[a[:,4]==s,2])
 tim[:]=near(fill,a[:,2]);_,assigned=match_detail(fill,side,a)
 res=dict(t=t,fill=fill,side=side,mask=mask,X=X,y=y,assigned=(assigned>=0).astype('i1'),tim=tim);np.savez_compressed(f,**res);return res

@nb.njit(cache=True)
def select(t,score,threshold,cooldown):
 # Single action at a source timestamp, resolve contradictory directions by higher causal score.
 # Ties determined by source array order (SELL before BUY); no future-fill feature.
 out=np.empty(len(t),np.int32);i=0;n=0;last=-10**18
 while i<len(t):
  j=i+1;best=i
  while j<len(t) and t[j]==t[i]:
   if score[j]>score[best]:best=j
   j+=1
  if score[best]>=threshold and t[i]-last>=cooldown:
   out[n]=best;n+=1;last=t[i]
  i=j
 return out[:n]

def grade(res,a,ix):
 t=res['fill'][ix];d=res['side'][ix];hit,matched=match_detail(t,d,a);return dict(proposals=len(ix),correct=int(hit.sum()),timing=len(pairs(t,a[:,2])[0]),recall=float(hit.mean()),precision=float(hit.sum()/max(1,len(ix))),volume_ratio=len(ix)/len(a))

def score_models(res,models):
 x=res['X'];mask=res['mask'];votes=x[:,42];op=x[:,43];w=models['weights'];
 # Simple predeclared current vote / weighted mechanism support; no clock information.
 support=x[:,:6]@w;opp=x[:,6:12]@w
 s={'vote_control':votes-.25*op+1e-3*support,'weighted_control':support-.35*opp,'logistic_current':models['log_current'].predict_proba(models['sc_current'].transform(x[:,models['cols']]))[:,1],'logistic_context':models['log_context'].predict_proba(models['sc_context'].transform(x))[:,1],'nonlinear_context':models['nonlinear'].predict(x),'factorized_context':models['timing'].predict(x)*models['direction'].predict(x)}
 return s

def fit_models(res,train):
 X=res['X'];y=res['y'];cols=list(range(12))+list(range(42,47))+list(range(47,53));
 # Fit weights on early May, normalized conditional correctness by mechanism, not historical reference quota.
 w=np.array([(y[train&(X[:,i]>0)].mean()) for i in range(6)],np.float64);w/=w.mean()
 def log(col):
  sc=StandardScaler();xx=sc.fit_transform(X[train][:,col]);m=LogisticRegression(C=.2,max_iter=200,solver='lbfgs');m.fit(xx,y[train]);return m,sc
 lc,sc=log(cols);lf,sf=log(slice(None))
 params=dict(objective='binary',metric='binary_logloss',learning_rate=.045,num_leaves=23,max_depth=5,min_data_in_leaf=150,max_bin=63,feature_fraction=.85,lambda_l2=3,verbosity=-1,num_threads=2,deterministic=True,force_col_wise=True,seed=261126)
 def train_lgb(mask,target):return lgb.train(params,lgb.Dataset(X[mask],label=target[mask],feature_name=FEATURES),num_boost_round=90)
 n=train_lgb(train,y);tm=train_lgb(train,res['tim']);dm=train_lgb(train&(res['tim']>0),y)
 out={'weights':w,'cols':cols,'log_current':lc,'sc_current':sc,'log_context':lf,'sc_context':sf,'nonlinear':n,'timing':tm,'direction':dm}
 # Portable model coefficients and feature names. All calibration/diagnostic labels excluded from inference.
 for name,model in [('nonlinear_context',n),('factorized_timing',tm),('factorized_direction',dm)]:model.save_model(str(O/(name+'.lgb')))
 meta={'features':FEATURES,'weights':w.tolist(),'current_cols':cols,'params':params,'fit_rows':int(train.sum()),'positives':int(y[train].sum()),'timing_positives':int(res['tim'][train].sum()),'logistic_current':{'mean':sc.mean_.tolist(),'scale':sc.scale_.tolist(),'coef':lc.coef_[0].tolist(),'intercept':float(lc.intercept_[0])},'logistic_context':{'mean':sf.mean_.tolist(),'scale':sf.scale_.tolist(),'coef':lf.coef_[0].tolist(),'intercept':float(lf.intercept_[0])}}
 (O/'router_fit.json').write_text(json.dumps(meta,indent=2));return out

def calibrate():
 r=prepare(5);a,_=target(5);cut=int(pd.Timestamp('2026-05-16T00:00:00Z').timestamp()*1000);train=r['t']<cut;cal=r['t']>=cut;ref=a[a[:,2]>=cut];models=fit_models(r,train);scores=score_models(r,models);c={k:v[cal] for k,v in r.items()};rows=[];chosen={}
 for name,score in scores.items():
  sc=score[cal];thresholds=np.unique(np.quantile(sc,np.r_[np.linspace(.05,.95,61),.965,.975,.985,.99]));
  for cd in [0,250,500,1000,1500,2500]:
   for threshold in thresholds:
    ix=select(c['t'],sc,float(threshold),cd);z=grade(c,ref,ix);rows.append(dict(name=name,threshold=float(threshold),cooldown=cd,**z))
  eligible=[z for z in rows if z['name']==name and .95<=z['volume_ratio']<=1.15];
  if eligible:chosen[name]=max(eligible,key=lambda z:(z['correct'],z['precision']))
  else:print('no volume-safe candidate',name,flush=True)
 # baseline grade May second half, source event boundary defined by decision clock.
 base=[]
 for n in NAMES:
  d=pd.read_csv(O/f'proposals_05.csv.gz');d=d[(d.model==n)&(d.decision_time_msc>=cut)];rr={'fill':d.fill_time_msc.to_numpy(),'side':d.side.to_numpy()};base.append(dict(name=n,**grade(rr,ref,np.arange(len(d)))))
 pd.DataFrame(base).to_csv(O/'calibration_baselines.csv',index=False)
 pd.DataFrame(rows).to_csv(O/'router_calibration.csv',index=False)
 champion=max(chosen.values(),key=lambda z:(z['correct'],z['precision'])) if chosen else None
 (O/'router_selected.json').write_text(json.dumps({'split_cut_msc':cut,'training':int(train.sum()),'calibration':int(cal.sum()),'calibration_targets':len(ref),'chosen':chosen,'champion':champion,'criterion':'max correct matches among 95-115% calibration volume; precision tiebreak. No frozen-month optimization'},indent=2))
 print('May',len(ref),'baseline',base,'chosen',chosen,'champion',champion,flush=True)
 return models,chosen,champion

# Load portable fits without refitting.
def load_models():
 z=json.loads((O/'router_fit.json').read_text());out={'weights':np.array(z['weights']),'cols':z['current_cols']}
 for kind,n in [('current','current'),('context','context')]:
  v=z['logistic_'+kind];s=StandardScaler();s.mean_=np.array(v['mean']);s.scale_=np.array(v['scale']);s.var_=s.scale_**2;s.n_features_in_=len(s.mean_);m=LogisticRegression();m.coef_=np.array([v['coef']]);m.intercept_=np.array([v['intercept']]);m.classes_=np.array([0,1]);m.n_features_in_=len(s.mean_);out['sc_'+kind]=s;out['log_'+kind]=m
 for key,name in [('nonlinear','nonlinear_context'),('timing','factorized_timing'),('direction','factorized_direction')]:out[key]=lgb.Booster(model_file=str(O/(name+'.lgb')))
 return out

def evaluate(m):
 cfg=json.loads((O/'router_selected.json').read_text());models=load_models();r=prepare(m);a,_=target(m);scores=score_models(r,models);rows=[]
 # raw exact-time dedup proposal union, allows simultaneous opposing actions; nondeployable diagnostic.
 u=grade(r,a,np.arange(len(r['t'])));rows.append(dict(month=m,name='raw_dedup_union',**u))
 for name,z in cfg['chosen'].items():
  ix=select(r['t'],scores[name],z['threshold'],z['cooldown']);rows.append(dict(month=m,name=name,**grade(r,a,ix)))
  if name==cfg['champion']['name']:
   _,mp=match_detail(r['fill'][ix],r['side'][ix],a);pd.DataFrame({'decision_time_msc':r['t'][ix],'fill_time_msc':r['fill'][ix],'side':r['side'][ix],'support_mask':r['mask'][ix],'score':scores[name][ix],'target_id':np.where(mp>=0,a[np.maximum(mp,0),0],-1)}).to_csv(O/f'router_champion_{m:02}.csv.gz',index=False)
 pd.DataFrame(rows).to_csv(O/f'router_grade_{m:02}.csv',index=False);print('frozen',m,rows,flush=True)

def qa():
 r=prepare(5);models=load_models();cfg=json.loads((O/'router_selected.json').read_text());n=min(30000,len(r['t'])-1)
 # Extend end to complete timestamp group. Causal history recomputation must match full run.
 n=np.searchsorted(r['t'],r['t'][n],side='right');s={k:v[:n] for k,v in r.items()};x=event_history(s['t'],s['side'],s['mask']);assert np.array_equal(x,s['X'][:,:47]);full=score_models(r,models);part=score_models(s,models);e={k:float(np.max(np.abs(full[k][:n]-part[k]))) for k in full};assert max(e.values())<1e-6
 counts={}
 for k,z in cfg['chosen'].items():
  i=select(r['t'],full[k],z['threshold'],z['cooldown']);j=select(s['t'],part[k],z['threshold'],z['cooldown']);assert np.array_equal(i[i<n],j);counts[k]=len(j)
 (O/'router_qa.json').write_text(json.dumps({'prefix_events':int(n),'history_feature_exact':True,'prediction_max_abs_delta':e,'prefix_proposals':counts},indent=2));print('router prefix QA',counts,flush=True)
if __name__=='__main__':
 if sys.argv[1]=='calibrate':calibrate()
 elif sys.argv[1]=='qa':qa()
 else:evaluate(int(sys.argv[1]))
