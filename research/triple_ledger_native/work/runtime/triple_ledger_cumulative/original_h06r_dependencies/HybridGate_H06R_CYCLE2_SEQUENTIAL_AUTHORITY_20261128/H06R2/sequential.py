import os,sys,pathlib,json,hashlib
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'H06R'))
import research as R
import numpy as np,pandas as pd
K=16;S=R.S;NA=R.NA;INF=R.INF;CONFIGS=R.CONFIGS+[R.STRESS]

def utility(y,kind):
 y=y.astype('f4');return y if kind=='cash' else y-.20*np.maximum(-y,0)-.40*np.maximum(-y-200,0)

def ridge(x,y):
 m=x.T@x;m.flat[::len(m)+1]+=max(20,len(x)*.004);return np.linalg.solve(m,x.T@np.clip(y,-2000,2000)).astype('f4')

def fit_groups(x,target,g,mask):
 co=np.zeros((6,x.shape[1]),'f4');valid=np.zeros(6,bool)
 for side in (0,1):
  broad=mask&(g//3==side);fallback=ridge(x[broad],target[broad]) if broad.sum()>=100 else None
  for state in range(3):
   k=side*3+state;u=mask&(g==k)
   if u.sum()>=100:co[k]=ridge(x[u],target[u]);valid[k]=True
   elif fallback is not None:co[k]=fallback;valid[k]=True
 return co,valid

def predict_groups(x,g,co,valid):
 p=np.zeros(len(x),'f4');ok=np.zeros(len(x),bool)
 for k in range(6):
  u=g==k
  if valid[k]:p[u]=x[u]@co[k];ok[u]=True
 return p,ok

def fit_policy(d,fit,days,kind):
 x,o,y,g,strict=d;N=len(x);# Strict resolved grid only for learning; never applied at inference.
 mask=fit&(strict==1)&(y[:,:K,0]!=NA).all(axis=1);ix=np.flatnonzero(mask);assert len(ix)>100
 x=x[ix];o=o[ix];y=y[ix];g=g[ix];days=days[ix];fold=days%2;z=[R.basis(x[:,j],'joint') for j in range(S)];u=utility(y[:,:K,0],kind);future=u[:,-1].copy();values=np.zeros((len(ix),K),'f4');values[:,-1]=future
 co=np.zeros((S,6,z[0].shape[1]),'f4');enabled=np.zeros((S,6),bool);counts=[]
 for j in range(K-2,-1,-1):
  target=future-u[:,j];a=z[j];gg=g[:,j];allmask=np.ones(len(ix),bool);co[j],enabled[j]=fit_groups(a,target,gg,allmask);p=np.zeros(len(ix),'f4');ok=np.zeros(len(ix),bool)
  for fl in (0,1):
   cc,ee=fit_groups(a,target,gg,fold!=fl);test=fold==fl;p[test],ok[test]=predict_groups(a[test],gg[test],cc,ee)
  # Out-of-fold continuation decision: no hindsight maximization; fallback exits now if no evidence.
  future=np.where(ok&(p>0),future,u[:,j]);values[:,j]=future;counts.append((j,len(ix),int((ok&(p>0)).sum())))
 # Exact observed reference request: compare stop now to policy at first STRICTLY later grid request.
 rr=o[:,16];later=(o[:,:K]>rr[:,None])&(o[:,:K]>0);first=later.argmax(axis=1);valid=(rr>0)&later.any(axis=1)&(y[:,16,0]!=NA);target=np.zeros(len(ix),'f4');target[valid]=values[np.arange(len(ix))[valid],first[valid]]-utility(y[valid,16,0],kind);co[16],enabled[16]=fit_groups(z[16],target,g[:,16],valid);counts.append((16,int(valid.sum()),0))
 return co,enabled,counts

def predict(d,model):
 x,o,y,g,st=d;co,enabled=model;out=np.full((len(x),S),np.nan,'f4')
 for j in list(range(K-1))+[16]:
  for k in range(6):
   if not enabled[j,k]:continue
   ii=np.flatnonzero((g[:,j]==k)&(o[:,j]>0))
   for start in range(0,len(ii),80000):
    z=ii[start:start+80000];out[z,j]=R.basis(x[z,j],'joint')@co[j,k]
 # at 29s request is mandatory if observed, never choose last earlier quote in hindsight.
 out[:,K-1]=np.where(o[:,K-1]>0,-1e9,np.nan)
 return out

def direct(d,p,bias):
 o=d[1][:,:K];mask=(o>0)&(p[:,:K]<=bias);r=np.where(mask,o,INF).min(axis=1);return np.where(r==INF,-1,r).astype('i4')

def early(r,d,p,th,role):
 o=d[1][:,:K];g=d[3][:,:K]%3;mask=(o>0)&((r[:,None]<=0)|(o<r[:,None]))&(p[:,:K]<-th);mask&=(g==2) if role=='harvest' else (g!=2);rr=np.where(mask,o,INF).min(axis=1);return np.where(rr==INF,r,rr).astype('i4')

def runner(r,d,p,th,role):
 o=d[1];g=d[3];eligible=(o[:,:K]>r[:,None])&(o[:,:K]>0);veto=(r>0)&(o[:,16]==r)&(p[:,16]>th)&(d[0][:,16,1]<29/30)&((g[:,16]%3==2) if role=='expand' else (g[:,16]%3!=2));stop=eligible&(p[:,:K]<=0);rr=np.where(stop,o[:,:K],INF).min(axis=1);rr=np.where(rr==INF,-1,rr);return np.where(veto,rr,r).astype('i4')

KINDS=['q_cash','q_risk','q_harvest','q_survive','q_expand','q_recover','q_cooperative']
def select(r,d,pc,pr,threshold):
 reqs={'reference':r.astype('i4'),'q_cash':direct(d,pc,0),'q_risk':direct(d,pr,0)}
 reqs['q_harvest']=early(r,d,pc,threshold['q_harvest'],'harvest');reqs['q_survive']=early(r,d,pr,threshold['q_survive'],'survive');reqs['q_expand']=runner(r,d,pc,threshold['q_expand'],'expand');reqs['q_recover']=runner(r,d,pr,threshold['q_recover'],'recover');a=reqs['q_harvest'];b=reqs['q_survive'];first=np.minimum(np.where(a!=r,a,INF),np.where(b!=r,b,INF));run=np.where(reqs['q_expand']!=r,reqs['q_expand'],reqs['q_recover']);reqs['q_cooperative']=np.where(first!=INF,first,run).astype('i4');return reqs

def calibration(q,f,s,r,d,days,split,pc,pr):
 gaps=np.zeros(len(q),'i4');gaps[1:]=np.cumsum(np.diff(q['t'])>2000,dtype='i4');base,bk,_=R.grade(q,gaps,f,s,r);valid=days>=split;ud=np.unique(days[valid]);th={k:1e9 for k in ['q_harvest','q_survive','q_expand','q_recover']};rec=[]
 for name in th:
  best=0
  for v in [0,5,10,20,40,80,160]:
   rr=(early(r,d,pc,v,'harvest') if name=='q_harvest' else early(r,d,pr,v,'survive') if name=='q_survive' else runner(r,d,pc,v,'expand') if name=='q_expand' else runner(r,d,pr,v,'recover'));cash,k,_=R.grade(q,gaps,f,s,rr);changed=valid&(rr!=r);common=changed&k&bk;diff=cash[common]-base[common];daily=np.array([diff[days[common]==i].sum() for i in ud]);lcb=daily.mean()-daily.std(ddof=1)/np.sqrt(len(daily)) if len(daily)>1 else -1e9;lost=int((changed&bk&~k).sum());delta=int(diff.sum());rec.append((name,v,int(common.sum()),delta,lost,lcb))
   if common.sum()>=30 and lost==0 and lcb>0 and delta>best:best=delta;th[name]=v
 return th,rec

def train(m,c):
 a=np.load(R.W/f'sample_{m-1}_{R.CONFIGS.index(c)}.npz');f,s,r,days=[a[k] for k in ['f','s','r','days']];d=tuple(a[k] for k in ['x','o','y','g','strict']);ud=np.unique(days);split=ud[max(1,int(.65*len(ud)))];q=R.raw(m-1);fit=q['t'][f]<split*86400000-30000;co={};counts=[]
 for kind in ['cash','risk']:
  cc,ee,nn=fit_policy(d,fit,days,kind);co[kind]=(cc,ee);counts += [(kind,*x) for x in nn]
 pc=predict(d,co['cash']);pr=predict(d,co['risk']);th,cal=calibration(q,f,s,r,d,days,split,pc,pr);return co,th,cal,counts

def score(q,gap,f,s,reqs,m,c):
 rows=[];r=reqs['reference']
 for lat in (0,250):
  b,bk,_=R.grade(q,gap,f,s,r,lat)
  for name,rr in reqs.items():
   v,k,e=R.grade(q,gap,f,s,rr,lat)
   for side in [-1,0,1]:
    mask=np.ones(len(f),bool) if side<0 else s==side;z=mask&k;com=z&bk;rows.append(dict(month=m,config=c,policy=name,side=side,latency_ms=lat,n=int(mask.sum()),known=int(z.sum()),wins=int((z&(v>0)).sum()),net_cents=int(v[z].sum()),common=int(com.sum()),delta_cents=int((v[com]-b[com]).sum()),lost_known=int((mask&bk&~k).sum()),new_known=int((mask&~bk&k).sum()),loss2=int((z&(v<=-200)).sum()),loss5=int((z&(v<=-500)).sum()),changed=int((mask&(rr!=r)).sum()),hold_ms=int((q['t'][e[z]]-q['t'][f[z]]).sum())))
 return rows

def run(m):
 q=R.raw(m);gap=np.zeros(len(q),'i4');gap[1:]=np.cumsum(np.diff(q['t'])>2000,dtype='i4');e=R.lib.make(R.ptr(q),len(q));h3=R.readzip('H03',f'refine_decisions_{m}.npz');h1=R.readzip('H01',f'decisions_{m:02}.npz');rows=[];save={};cal=[];counts=[];modelstore={};ths={};qa=[];store={}
 for c in CONFIGS:
  a=R.load_entries(m,c);f=a['fill_ordinal'].copy();s=a['side'].copy();assert np.array_equal(q['t'][f],a['fill_ms']) and np.array_equal(q['b'][f],a['fill_bid_cents']) and np.array_equal(q['a'][f],a['fill_ask_cents']);r=(h3['ordered_initial'] if c==CONFIGS[0] else R.timer(q,f) if c==R.STRESS else h1[c.replace(' ','_')+'_timer28_request']).copy();d=R.scan(e,f,s,r)
  if m>1:
   if c==R.STRESS:co,th=store[CONFIGS[0]]
   else:
    co,th,cl,nn=train(m,c);store[c]=(co,th);cal += [(m,c,*x) for x in cl];counts += [(m,c,*x) for x in nn];ths[c]=th
    for kind,(cc,ee) in co.items():modelstore[c+'_'+kind+'_co']=cc;modelstore[c+'_'+kind+'_enabled']=ee
   pc=predict(d,co['cash']);pr=predict(d,co['risk']);reqs=select(r,d,pc,pr,th)
   # Sample physically truncated replay of each policy; compare only requests actually observable before cut.
   idx=np.sort(np.random.default_rng(300+m).choice(len(f),min(1000,len(f)),False));cut=int(f[idx[len(idx)//2]]+100);idx=idx[f[idx]<cut];ep=R.lib.make(R.ptr(q[:cut]),cut);dt=R.scan(ep,f[idx],s[idx],r[idx]);R.lib.destroy(ep);pt=predict(dt,co['cash']);prt=predict(dt,co['risk']);rq=select(r[idx],dt,pt,prt,th);checks=0
   for k in KINDS:
    full=reqs[k][idx];short=rq[k];obs=((full>0)&(f[idx]+full<cut))|((short>0)&(f[idx]+short<cut));assert np.array_equal(full[obs],short[obs]),(m,c,k);checks+=int(obs.sum())
   qa.append((m,c,checks))
  else:reqs={'reference':r.astype('i4'),**{k:r.astype('i4').copy() for k in KINDS}}
  rows+=score(q,gap,f,s,reqs,m,c);save.update({c+'_'+k:v for k,v in reqs.items()});del d;print('seq',m,c,len(f),flush=True)
 R.lib.destroy(e);files={f'month_{m}.csv':pd.DataFrame(rows),f'cal_{m}.csv':pd.DataFrame(cal,columns=['month','config','policy','threshold','changed_common','delta_cents','lost_known','lcb']),f'fit_{m}.csv':pd.DataFrame(counts,columns=['month','config','utility','stage','train_paths','oof_continue']),f'qa_{m}.csv':pd.DataFrame(qa,columns=['month','config','prefix_requests'])}
 for n,v in files.items():v.to_csv(D/n,index=False)
 np.savez_compressed(D/f'decisions_{m}.npz',**save);np.savez_compressed(D/f'models_{m}.npz',**modelstore);(D/f'thresholds_{m}.json').write_text(json.dumps(ths,indent=2));names=list(files)+[f'decisions_{m}.npz',f'models_{m}.npz',f'thresholds_{m}.json'];(D/f'completed_{m}.json').write_text(json.dumps({'month':m,'files':{n:R.sha(D/n) for n in names}},indent=2));print('completed seq',m,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
