import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='2'
import sys,json,hashlib,zipfile,pathlib
import numpy as np,pandas as pd,numba as nb,lightgbm as lgb
P=pathlib.Path(__file__).resolve().parent; C=P.parent/'LN_COOP';sys.path.insert(0,str(C))
from router import prepare,select,grade,FEATURES
from forensics import target,match_detail,NAMES
O=P/'results';O.mkdir(exist_ok=True); CUT=1778889600000
SPECS=[('16',2,8,'grid_selected.json','lattice'),('19',1,4,'graph_selected.json','graph'),('21',2,6,'selected.json','micro_supervised'),('25',0,2,'selectedctx.json','context50')]
FN=FEATURES+[f'{m}_{f}' for m in NAMES[2:] for f in ['same','opp','same_delta1','opp_delta1','same_delta5','age','observed']]
PARAM=dict(objective='binary',learning_rate=.045,num_leaves=19,max_depth=5,min_data_in_leaf=120,max_bin=63,feature_fraction=.9,lambda_l2=5,verbosity=-1,num_threads=2,deterministic=True,force_col_wise=True,seed=261126)
def verify():
 p=C/'LN_SIX_MODEL_FORENSIC_COOPERATION_AUDIT_20261126.zip'
 with zipfile.ZipFile(p) as z:
  m=json.loads(z.read('MANIFEST.json'));assert z.testzip() is None
  for n,h in m.items():assert hashlib.sha256(z.read(n)).hexdigest()==h,n
  # Verify cached proposal source against archived bytes (events regenerated in separate QA).
  for i in range(5,10):
   n=f'results/proposals_{i:02}.csv.gz';assert hashlib.sha256((C/n).read_bytes()).hexdigest()==m[n]
 (O/'parent_qa.json').write_text(json.dumps(dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),members=len(m)),indent=2))
def augment(r,m):
 t=r['t'];d=r['side'];parts=[]
 for v,k,w,cfg,name in SPECS:
  a=np.memmap(C/v/f'raw{m:02}.bin',dtype=[('t','<i8'),('fill','<i8'),('p','<f4',(w,))],mode='r');at=a['t'];s=json.loads((C/v/cfg).read_text());h=s[name]['h'] if v=='25' else next(x for x in s if x['name']==name)['hi'];corr=pd.read_csv(C/v/'phase_context_fit.csv').correction.to_numpy('f4') if v=='25' else None
  def get(q):
   i=np.searchsorted(at,q,side='right')-1;valid=i>=0;i=np.maximum(i,0);p=np.array(a['p'][i,2*k:2*k+2],dtype='f4');tt=at[i]
   if corr is not None:
    tot=p.sum(1);c=corr[(tt//5000)%12]**.5;p*= (c/(1-tot+c*tot))[:,None]
   p[~valid]=0;return np.where(d>0,p[:,0],p[:,1])/h,np.where(d>0,p[:,1],p[:,0])/h,np.where(valid,q-tt,60000),valid
  s0,o0,age,valid=get(t);s1,o1,_,_=get(t-1000);s5,_,_,_=get(t-5000);parts.append(np.column_stack([s0,o0,s0-s1,o0-o1,s0-s5,np.log1p(age/1000.),valid]).astype('f4'));del a
 x=np.column_stack([r['X'],*parts]).astype('f4');assert x.shape[1]==len(FN) and np.isfinite(x).all();return x
@nb.njit(cache=True)
def future_label(t,y):
 pos=t[y>0];out=np.zeros(len(t),np.int8)
 for i in range(len(t)):
  j=np.searchsorted(pos,t[i],side='right');out[i]=j<len(pos) and pos[j]<=t[i]+1500
 return out
def train(r,x):
 mask=(r['t']<CUT-5000)&(r['fill']<CUT);y=r['y'];models={}
 def fit(name,idx,label,rounds=90):
  mod=lgb.train(PARAM,lgb.Dataset(x[idx],label=label[idx],feature_name=FN),num_boost_round=rounds);mod.save_model(str(O/(name+'.lgb')));models[name]=mod;print('fit',name,int(idx.sum()),int(label[idx].sum()),flush=True)
 fit('pooled',mask,y);fit('timing',mask,r['tim']);fit('direction',mask&(r['tim']>0),y)
 for i in range(6):fit('expert'+str(i),mask&(r['X'][:,i]>0),y,70)
 fit('wait',mask,future_label(r['t'],y),70)
 (O/'fit.json').write_text(json.dumps(dict(features=FN,fit_rows=int(mask.sum()),params=PARAM,cut=CUT),indent=2));return models
def scores(r,x,models):
 p=models['pooled'].predict(x);f=models['timing'].predict(x)*models['direction'].predict(x);e=np.column_stack([models['expert'+str(i)].predict(x) for i in range(6)]);valid=r['X'][:,:6]>0
 u=.65*e+.35*p[:,None];u[~valid]=-1;auth=u.argmax(1).astype('i4');mx=u.max(1);avg=np.sum(np.where(valid,u,0),axis=1)/valid.sum(1);w=models['wait'].predict(x)
 return dict(pooled=p,factorized=f,authority_max=mx,authority_soft=.5*mx+.5*avg,authority_blend=.5*p+.25*f+.25*mx,authority_factor=.6*f+.4*mx),w,auth
@nb.njit(cache=True)
def decode(t,side,score,wait,auth,threshold,cooldown,penalty,waitcost,decay):
 out=np.empty(len(t),np.int32);n=0;i=0;last=-10**18;prevside=0;pa=-1;load=0.;prev=t[0]
 while i<len(t):
  now=t[i];load*=np.exp(-(now-prev)/decay);prev=now;j=i+1
  while j<len(t) and t[j]==now:j+=1
  best=i;bu=-1e9
  for k in range(i,j):
   u=score[k]-waitcost*wait[k]-penalty*load*(1.0 if side[k]==prevside else .55)*(1.2 if auth[k]==pa else 1.0)
   if u>bu:best=k;bu=u
  if bu>=threshold and now-last>=cooldown:
   out[n]=best;n+=1;last=now;prevside=side[best];pa=auth[best];load+=1.
  i=j
 return out[:n]
def sub(r,ix):return {k:v[ix] for k,v in r.items()}
def metric(r,a,ix):
 g=grade(r,a,ix);h,_=match_detail(r['fill'][ix],r['side'][ix],a);ph=a[:,2]%60000;g['late_correct']=int((h&(ph>=30000)&(ph<45000)).sum());return g
B=json.loads((C/'results/router_selected.json').read_text())['champion'];BM=lgb.Booster(model_file=str(C/'results/nonlinear_context.lgb'))
def cal(r,x,models):
 z=r['t']>=CUT;rr=sub(r,z);a,_=target(5);a=a[a[:,2]>=CUT];ss,w,auth=scores(r,x,models);w=w[z];auth=auth[z];rows=[];chosen={};base=metric(rr,a,select(rr['t'],BM.predict(rr['X']),B['threshold'],B['cooldown']));print('cal base',base,flush=True)
 for name,s0 in ss.items():
  s=s0[z];options=[]
  for cd,pen,wc,decay in [(1500,0,0,2500),(1000,0,0,2500),(500,.025,0,2500),(250,.045,0,2500),(250,.075,0,4000),(500,.03,.08,2500),(250,.045,.12,3500),(0,.04,.05,1500)]:
   for h in np.unique(np.quantile(s-wc*w,np.linspace(.34,.87,32))):
    ix=decode(rr['t'],rr['side'],s,w,auth,h,cd,pen,wc,decay);g=metric(rr,a,ix);row=dict(name=name,threshold=float(h),cooldown=cd,penalty=pen,waitcost=wc,decay=decay,**g);rows.append(row)
    if .95<=g['volume_ratio']<=1.15 and g['proposals']<=base['proposals']:options.append(row)
  if options:chosen[name]=max(options,key=lambda g:(g['correct'],g['precision'],g['late_correct']));print('cal',name,chosen[name],flush=True)
 feasible=[z for z in rows if .95<=z['volume_ratio']<=1.15 and z['proposals']<=base['proposals'] and z['late_correct']>=max(base['late_correct']*2,35) and z['correct']>=base['correct']*.98]
 if feasible:chosen['balanced_challenger']=max(feasible,key=lambda g:(g['correct'],g['late_correct'],g['precision']))
 champion=max(chosen.values(),key=lambda g:(g['correct'],g['precision']));pd.DataFrame(rows).to_csv(O/'calibration.csv',index=False);out=dict(baseline=base,chosen=chosen,champion=champion,criterion='May only max matches, at most parent proposals and 95-115% reference volume');(O/'selected.json').write_text(json.dumps(out,indent=2));print('selected',champion,flush=True);return out
def run(r,ss,w,auth,g):return decode(r['t'],r['side'],ss[g['name']],w,auth,g['threshold'],g['cooldown'],g['penalty'],g['waitcost'],g['decay'])
def evaluate(models,sel):
 rows=[];coh=[];attrib=[];qa=[];g=sel['champion']
 for m in range(5,10):
  r=prepare(m);x=augment(r,m);a,meta=target(m);ss,w,auth=scores(r,x,models);choices={'frozen_parent':select(r['t'],BM.predict(r['X']),B['threshold'],B['cooldown'])}
  for n,v in sel['chosen'].items():choices[n]=run(r,ss,w,auth,v)
  k=np.searchsorted(r['t'],r['t'][30000],side='left');rp=sub(r,slice(0,k));xp=augment(rp,m);assert np.array_equal(xp,x[:k]);sp,wp,ap=scores(rp,xp,models);assert np.max(np.abs(sp[g['name']]-ss[g['name']][:k]))<1e-12;ix=run(rp,sp,wp,ap,g);full=run(r,ss,w,auth,g);assert np.array_equal(ix,full[full<k]);qa.append(dict(month=m,prefix=int(k),admissions=len(ix)))
  bh,_=match_detail(r['fill'][choices['frozen_parent']],r['side'][choices['frozen_parent']],a)
  for n,ix in choices.items():
   h,mp=match_detail(r['fill'][ix],r['side'][ix],a);gg=metric(r,a,ix);rows.append(dict(name=n,month=m,**gg,new=int((h&~bh).sum()),lost=int((bh&~h).sum())))
   for lo,hi in [(0,5),(5,10),(10,20),(20,30),(30,45),(45,60)]:
    mk=(a[:,2]%60000>=lo*1000)&(a[:,2]%60000<hi*1000);coh.append(dict(name=n,month=m,phase=f'{lo}-{hi-1}',ledger=int(mk.sum()),correct=int((h&mk).sum())))
   if n!='frozen_parent':
    for i in range(6):
     f=auth[ix]==i;attrib.append(dict(name=n,month=m,authority=NAMES[i],proposals=int(f.sum()),correct=int((f&(mp>=0)).sum())))
   if n in ['frozen_parent',g['name'],'balanced_challenger']:
    pd.DataFrame(dict(decision_time_msc=r['t'][ix],fill_time_msc=r['fill'][ix],side=r['side'][ix],authority=np.where(n=='frozen_parent',-1,auth[ix]),target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(O/f'{n}_{m:02}.csv.gz',index=False)
  print('eval',m,[(q['name'],q['correct'],q['proposals'],q['late_correct']) for q in rows if q['month']==m],flush=True)
 d=pd.DataFrame(rows);d.to_csv(O/'monthly.csv',index=False);pd.DataFrame(coh).to_csv(O/'phase.csv',index=False);pd.DataFrame(attrib).to_csv(O/'authority.csv',index=False);(O/'prefix_qa.json').write_text(json.dumps(qa,indent=2));q=d[d.month>=6].groupby('name').agg(proposals=('proposals','sum'),correct=('correct','sum'),late=('late_correct','sum'),new=('new','sum'),lost=('lost','sum'),min_volume=('volume_ratio','min'),max_volume=('volume_ratio','max'));q['recall']=q.correct/109193;q['precision']=q.correct/q.proposals;q.to_csv(O/'summary.csv');print(q.to_string(),flush=True)
if __name__=='__main__':
 verify();r=prepare(5);x=augment(r,5);models=train(r,x);sel=cal(r,x,models);evaluate(models,sel)
