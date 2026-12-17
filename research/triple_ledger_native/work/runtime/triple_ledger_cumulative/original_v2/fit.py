import os,sys,json,time
from pathlib import Path
import numpy as np,pandas as pd,lightgbm as lgb
from numba import njit
from aovl30 import QT
RESUME=os.environ.get('AOVL_RESUME','1')=='1'
work,raw,out=map(Path,sys.argv[1:]); N=228;DT=np.dtype([('id','<i8'),('t','<i8'),('decision_t','<i8'),('f','<i4'),('kind','<i4'),('complete','<i4'),('gap','<i4'),('y','<f4',(2,12)),('x','<f4',(N,))]);RNG=np.random.default_rng(41031)
a={m:np.memmap(work/f'rows{m:02}.bin',DT,'r') for m in range(1,10)};execs={m:np.load(work/f'exec{m:02}.npz') for m in a};models=out/'models';models.mkdir(exist_ok=True);names=['r1','r2','r3']; info={};pred={}
# Same anchors/clock populations on all model comparisons. Fit January-April, select May, freeze June-Sept.
def draw(mask,cap):
 i=np.flatnonzero(mask);return np.sort(RNG.choice(i,min(len(i),cap),replace=False))
def features(r):return np.ascontiguousarray(r['x'])
def fit(X,y,obj,name,side,rounds=48):
 # Independently fit BUY and SELL heads; no mirror coefficients. Objective-specific losses.
 params=dict(objective=obj,verbosity=-1,num_threads=4,num_leaves=23 if obj=='binary' else 31,learning_rate=.08,min_data_in_leaf=100,feature_fraction=.82,bagging_fraction=.85,bagging_freq=1,seed=430+side,max_bin=63,force_col_wise=True)
 if obj=='huber':params['alpha']=.9
 mod=lgb.train(params,lgb.Dataset(X,label=y),num_boost_round=rounds);mod.save_model(str(models/f'{name}.txt'));info[name]={'n':len(y),'objective':obj,'rounds':rounds,'side':side};return mod
# sample fixed chronological training blocks (both anchors and quote-derived candidate populations).
Xs=[];Ys=[];Es=[];Ks=[]
for m in range(1,5):
 r=a[m];strict=(r['complete']==1)&(r['gap']<=2000); ix=np.sort(np.r_[draw(strict&(r['kind']==0),28000),draw(strict&(r['kind']==1),10000),draw(strict&(r['kind']==2),10000)]);Xs.append(features(r[ix]));Ys.append(r['y'][ix]);Es.append(execs[m]['net'][ix]);Ks.append(r['kind'][ix])
X=np.concatenate(Xs);Y=np.concatenate(Ys);E=np.concatenate(Es);kind=np.concatenate(Ks);del Xs,Ys,Es,Ks
# cycle 1: prior eight clocks and reference-only labels; separate probabilities and peak value heads.
# cycle 2: expand to HTF, intrinsic directional states, and matured 120s shadow book. Include independent probes.
# cycle 3: learn two executable exit-action payoffs per side, independent of hindsight peaks.
trained={}
for cyc,mask,cols in [('r1',kind==0,np.arange(128)),('r2',np.isin(np.arange(len(kind)),np.r_[draw(kind==0,40000),draw(kind==1,40000),draw(kind==2,40000)]),np.arange(N))]:
 xx=np.ascontiguousarray(X[mask][:,cols]);yy=Y[mask];trained[cyc]=[]
 for s in range(2):
  # BUY and SELL separate targets. Fit robust peak expectation and probability of profitability.
  
  if cyc=='r1' and RESUME and (models/f'{cyc}_{s}_prob.txt').exists() and (models/f'{cyc}_{s}_peak.txt').exists():
   p=lgb.Booster(model_file=str(models/f'{cyc}_{s}_prob.txt'));v=lgb.Booster(model_file=str(models/f'{cyc}_{s}_peak.txt'));info[f'{cyc}_{s}_prob']={'n':None,'objective':'binary','rounds':40,'side':s,'preserved_first_run':True};info[f'{cyc}_{s}_peak']={'n':None,'objective':'regression','rounds':48,'side':s,'preserved_first_run':True}
  else:
   p=fit(xx,(yy[:,s,0]>0).astype(int),'binary',f'{cyc}_{s}_prob',s,25);v=fit(xx,np.arcsinh(yy[:,s,0]/100),'regression',f'{cyc}_{s}_peak',s,28)
  trained[cyc].append((p,v));print('fit',cyc,s,flush=True)
 del xx,yy
# Third iteration: economic execution learning over independent market probes only.
# Both action policies are causal, evaluated on same entries. Fit separate side and policy heads.
trained['r3']=[]
for s in range(2):
 heads=[]
 for j in range(2):
  good=draw((kind>0)&np.isfinite(E[:,s,j]),55000);xx=np.ascontiguousarray(X[good]);yy=np.clip(E[good,s,j],-1500,1500)/100
  heads.append(fit(xx,yy,'regression',f'r3_{s}_{j}_execution',s,25));del xx
 trained['r3'].append(heads);print('fit r3',s,flush=True)
del X,Y,E,kind
(out/'training_receipt.json').write_text(json.dumps(info,indent=2))
# Predict each month in blocks. All scores depend only on decision-time features.
for m,r in a.items():
 if (work/f'pred{m:02}.npz').exists():
  zz=np.load(work/f'pred{m:02}.npz');pred[m]=(zz['r1'],zz['r2'],zz['r3']);continue
 n=len(r);p1=np.empty((n,2,2),np.float32);p2=p1.copy();p3=p1.copy()
 for l in range(0,n,30000):
  sl=slice(l,min(n,l+30000));x=features(r[sl]);x1=np.ascontiguousarray(x[:,:128])
  for s in range(2):
   for j,model in enumerate(trained['r1'][s]):p1[sl,s,j]=model.predict(x1,num_threads=4)
   for j,model in enumerate(trained['r2'][s]):p2[sl,s,j]=model.predict(x,num_threads=4)
   for j,model in enumerate(trained['r3'][s]):p3[sl,s,j]=model.predict(x,num_threads=4)
 np.savez(work/f'pred{m:02}.npz',r1=p1,r2=p2,r3=p3);pred[m]=(p1,p2,p3);print('scored',m,flush=True)
# May calibration: fit relative weight of independent heads using sole-profitable direction, balanced anchor & independent populations.
# Fixed candidate grid is research design, not a new mandatory gate. Freeze before June-Sept.
cal=a[5]; y=cal['y'][:,:,0];good=(cal['complete']==1)&(cal['gap']<=2000);exclusive=(y[:,0]>0)^(y[:,1]>0);truth=y[:,1]>0
scores=[];chosen={}
for ci,cyc in enumerate(['r1','r2']):
 p=pred[5][ci]
 for w in [0,.25,.5,1,2,4]:
  sc=p[:,:,1]+w*p[:,:,0];side=sc[:,1]>sc[:,0];ms=[good&exclusive&(cal['kind']==0),good&exclusive&(cal['kind']>0)];acc=[float(np.mean(side[z]==truth[z])) for z in ms];scores.append(dict(cycle=cyc,weight=w,anchor_acc=acc[0],probe_acc=acc[1],mean_acc=np.mean(acc)))
 best=max((x for x in scores if x['cycle']==cyc),key=lambda z:z['mean_acc']);chosen[cyc]=best['weight']
# cycle 3 blends predicted executable economic outcomes with independent opportunity heads; no leakage, only May calibration.
for w in [0,.25,.5,1,2,4]:
 p=pred[5][1];e=pred[5][2];sc=e.max(axis=2)+w*(p[:,:,1]+chosen['r2']*p[:,:,0]);side=sc[:,1]>sc[:,0];ms=[good&exclusive&(cal['kind']==0),good&exclusive&(cal['kind']>0)];acc=[float(np.mean(side[z]==truth[z])) for z in ms];scores.append(dict(cycle='r3',weight=w,anchor_acc=acc[0],probe_acc=acc[1],mean_acc=np.mean(acc)))
chosen['r3']=max((x for x in scores if x['cycle']=='r3'),key=lambda z:z['mean_acc'])['weight'];pd.DataFrame(scores).to_csv(out/'calibration.csv',index=False);(out/'fit_receipt.json').write_text(json.dumps(dict(train='January-April',calibration='May',frozen='June-September',heads=info,chosen=chosen),indent=2));print('chosen',chosen,flush=True)
@njit
def book(f,e,net,duration,eligible,slot_count,entry_ok):
 # f and e are quote ordinals. Only eligibility, predicted direction/policy and causal entry expiry determine entry.
 # Precomputed exits are used only for releasing occupied slots, never for ranking entries.
 slots=np.full(slot_count,-1,np.int32);accepted=np.zeros(len(f),np.bool_);expired=0;occupied=0;unclosed=0
 for i in range(len(f)):
  if not eligible[i]:continue
  if not entry_ok[i]:expired+=1;continue
  j=-1
  for k in range(slot_count):
   if slots[k]<0 or slots[k]<=f[i]-1:j=k;break
  if j<0:occupied+=1;continue
  accepted[i]=True
  if e[i]<0:slots[j]=2147483647;unclosed+=1
  else:slots[j]=e[i]
 return accepted,expired,occupied,unclosed
rows=[];port=[];daily=[];predout=[]
for m,r in a.items():
 p1,p2,p3=pred[m]; yy=r['y'][:,:,0];good=(r['complete']==1)&(r['gap']<=2000);ex=(yy[:,0]>0)^(yy[:,1]>0);truth=yy[:,1]>0; rr=np.arange(len(r)); q=np.memmap(raw/f'month{m:02}.bin',QT,'r'); z=execs[m];ee=z['e'];nn=z['net'];dd=z['duration'];
 # Common directional comparison: all three execute identical matured-memory profit-capture policy.
 # Also report r3's economically selected exit arm separately.
 sc1=p1[:,:,1]+chosen['r1']*p1[:,:,0];sc2=p2[:,:,1]+chosen['r2']*p2[:,:,0];sc3=p3.max(axis=2)+chosen['r3']*sc2
 for label,sc in [('r1',sc1),('r2',sc2),('r3',sc3)]:
  s=(sc[:,1]>sc[:,0]).astype('i4');peak=yy[rr,s];best=yy.max(axis=1)
  for k in range(3):
   for scope,mask in [('all_observed',(r['kind']==k)&(r['complete']==1)),('strict',(r['kind']==k)&good)]:
    exi=mask&ex;correct=(s==truth)&exi; # unique-only directional comparison, independent of future holding
    for cohort,c in [('all',mask),('buy_only',exi&~truth),('sell_only',exi&truth),('high_value',exi&(best>=400))]:
     x=exi&c;rows.append(dict(month=m,model=label,kind=k,scope=scope,cohort=cohort,n=int(c.sum()),exclusive=int(x.sum()),correct=int((correct&c).sum()),best_peak_cents=int(np.sum(best[c],dtype='float64')),chosen_peak_cents=int(np.sum(peak[c],dtype='float64')),direction_regret_cents=int(np.sum(best[c]-peak[c],dtype='float64'))))
  # only independent clock/event union; duplicate candidate ordinals removed, no anchors used to trigger entries.
  ix=np.flatnonzero(r['kind']>0);ix=ix[np.r_[True,np.diff(r['f'][ix])!=0]];f=r['f'][ix];entry_ok=(r['t'][ix]-r['decision_t'][ix])<=2000
  for arm in ['common_capture','selected_exit'] if label=='r3' else ['common_capture']:
   pol=np.ones(len(r),np.int32) if arm=='common_capture' else np.argmax(p3[rr,s,:],axis=1).astype('i4');e=ee[rr,s,pol][ix];net=nn[rr,s,pol][ix];dur=dd[rr,s,pol][ix];eligible=np.ones(len(ix),bool);accepted,expired,occ,unclosed=book(f,e,net,dur,eligible,3,entry_ok);closed=accepted&(e>=0);v=net[closed].astype(np.int64);ct=int(closed.sum());late=int((dur[closed]>30000).sum());port.append(dict(month=m,model=label,arm=arm,candidates=len(ix),accepted=int(accepted.sum()),closed=ct,expired=expired,occupied=occ,unclosed=unclosed,late=late,net_cents=int(v.sum()),wins=int((v>0).sum()),gross_profit_cents=int(v[v>0].sum()),gross_loss_cents=int(v[v<0].sum())))
   d=pd.DataFrame(dict(day=pd.to_datetime(q['t'][e[closed]],unit='ms').strftime('%Y-%m-%d'),net=v,late=dur[closed]>30000));d['win']=d.net>0;g=d.groupby('day').agg(n=('net','size'),net_cents=('net','sum'),wins=('win','sum'),late=('late','sum')).reset_index();g['model']=label;g['arm']=arm;g['month']=m;daily.append(g)
  # Save compact fixed-anchor decision records (not raw quote data or bulk feature cache).
  ix=np.flatnonzero(r['kind']==0);predout.append(pd.DataFrame(dict(month=m,id=r['id'][ix],model=label,selected_side=np.where(s[ix]==0,'BUY','SELL'),buy_score=sc[ix,0],sell_score=sc[ix,1])))
 print('evaluated',m,flush=True)
pd.DataFrame(rows).to_csv(out/'directional_monthly.csv',index=False);pd.DataFrame(port).to_csv(out/'portfolio_monthly.csv',index=False);pd.concat(daily).to_csv(out/'portfolio_daily.csv',index=False);pd.concat(predout).to_csv(out/'reference_predictions.csv.gz',index=False,compression={'method':'gzip','compresslevel':4});
rr=pd.DataFrame(rows); pp=pd.DataFrame(port)
for name,mask in [('all',rr.month>=1),('frozen',rr.month>=6)]:
 t=rr[mask&(rr.scope=='strict')&(rr.cohort=='all')].groupby(['model','kind'])[['n','exclusive','correct','direction_regret_cents','best_peak_cents','chosen_peak_cents']].sum().reset_index();t['accuracy']=t.correct/t.exclusive;t['split']=name;print(t.to_string(index=False));t.to_csv(out/f'directional_{name}.csv',index=False)
for name,mask in [('all',pp.month>=1),('frozen',pp.month>=6)]:
 t=pp[mask].groupby(['model','arm'])[['candidates','accepted','closed','expired','occupied','unclosed','late','net_cents','wins','gross_profit_cents','gross_loss_cents']].sum().reset_index();t['win_rate']=t.wins/t.closed;t['profit_factor']=t.gross_profit_cents/-t.gross_loss_cents;t['split']=name;t.to_csv(out/f'portfolio_{name}.csv',index=False);print(t.to_string(index=False))
