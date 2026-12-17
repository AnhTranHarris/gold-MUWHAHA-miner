from research import *
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
CL=C.CDLL(str(D/'local.so'));CL.rolling.argtypes=[P,P,P,P,P,P,I,I,I,P,I,P]
WIN=np.array([7000,14000,45000,180000],'i4');W=np.array([.4,.3,.2,.1]);NAMES=['local_coarse','local_context','local_ledger','ridge_context','ridge_ledger']
# Exact quote-state conditions measured at crossing. No future state is used.
def groups(p,cut):
 side=p['side'];tier=p['j'];x=p['x'];trend=(x[:,38]>=0).astype('i4')*2+(x[:,46]>=0);age=np.searchsorted([1.,5.],x[:,1]);vol=(x[:,48]>=cut).astype('i4');coarse=side.astype('i4')*K+tier;fine=((coarse*4+trend)*3+age)*2+vol;return coarse.astype('i4'),fine.astype('i4')
def label(p):
 ok=(p['k']&p['bk']).all(1);d=(p['v']-p['base'])/100.;rob=d.min(1);cv=(p['base'].min(1)<=0)&(p['v'].min(1)>0);damage=(p['base'].min(1)>=500)&(p['v'].min(1)<500);retain=p['v'].min(1)>0
 v=np.column_stack([d,rob,np.maximum(rob,0),np.maximum(-rob,0),cv,damage,retain,ok]).astype('f8');v[~ok]=0;return v

def prior(p,cut):
 # prior-month only; support-aware shrinkage toward same-direction and tier.
 co,fi=groups(p,cut);y=label(p);c=np.zeros((2*K,10));f=np.zeros((2*K*24,10));np.add.at(c,co,y);np.add.at(f,fi,y);cm=c[:,:9]/np.maximum(1,c[:,9:]);fm=(f[:,:9]+25*cm[np.arange(len(f))//24])/(f[:,9:]+25);return cm,fm

def rolling(p,z,grp,y):
 ts=np.ascontiguousarray(p['ts'],'i8');mt=np.ascontiguousarray(z['ts'][p['i']]+30000,'i8');qo=np.argsort(ts,kind='stable').astype('i4');mo=np.argsort(mt,kind='stable').astype('i4');grp=np.ascontiguousarray(grp,'i4');y=np.ascontiguousarray(y,'f8');o=np.zeros((len(ts),4,y.shape[1]),'f4');CL.rolling(ptr(ts),ptr(qo),ptr(mt),ptr(mo),ptr(grp),ptr(y),len(ts),int(grp.max())+1,y.shape[1],ptr(WIN),4,ptr(o));return o

def teacherprior(p,cut):
 # Positive ledger teacher: conditional desired remaining recorded gain, not a success denominator.
 x=p['sx'];co=p['ss'].astype('i4')*K+np.searchsorted(A,x[:,18]*100).clip(0,K-1);trend=(x[:,38]>=0).astype('i4')*2+(x[:,46]>=0);age=np.searchsorted([1.,5.],x[:,1]);vol=(x[:,48]>=cut).astype('i4');fi=((co*4+trend)*3+age)*2+vol;cash=p['sv']/100.;y=np.column_stack([np.maximum(cash-x[:,0],0),(cash>=5),np.ones(len(x))]);c=np.zeros((2*K,3));f=np.zeros((2*K*24,3));np.add.at(c,co,y);np.add.at(f,fi,y);cm=c[:,:2]/np.maximum(1,c[:,2:]);return (f[:,:2]+20*cm[np.arange(len(f))//24])/(f[:,2:]+20)

def state(p,z,prev):
 cut=float(np.median(prev['x'][:,48])) if prev is not None else .1;co,fi=groups(p,cut);y=label(p);cp,fp=prior(prev,cut) if prev is not None else (np.zeros((2*K,9)),np.zeros((2*K*24,9)));c=rolling(p,z,co,y);f=rolling(p,z,fi,y);# weighted overlapping estimates, no double counting as independent observations
 cm=(c[:,:,:9]+8*cp[co,None,:])/(c[:,:,9:]+8);fm=(f[:,:,:9]+5*cm)/(f[:,:,9:]+5);cm=(cm*W[None,:,None]).sum(1);fm=(fm*W[None,:,None]).sum(1);cm=.6*cm+.4*cp[co];fm=.65*fm+.35*fp[fi];te=teacherprior(prev,cut)[fi] if prev is not None else np.zeros((len(fi),2));X=np.column_stack([p['x'],p['h'],cm,fm]);return X,cm,fm,te,c[:,:,9],f[:,:,9]

def ridgefit(p,X,te):
 ok=(p['k']&p['bk']).all(1);y=label(p)[:,:9];models={}
 for name,xx in [('ridge_context',X),('ridge_ledger',np.column_stack([X,te]))]:
  models[name]=[]
  for s in [0,1]:
   u=ok&(p['side']==s);sc=StandardScaler().fit(xx[u]);xs=np.clip(sc.transform(xx[u]),-6,6);model=Ridge(alpha=.08*len(xs),solver='cholesky').fit(xs,y[u]);models[name].append((sc,model))
 return models

def predict(p,X,cm,fm,te,mo):
 scores={'local_coarse':cm,'local_context':fm,'local_ledger':fm.copy()};scores['local_ledger'][:,0:3]-=.12*te[:,0,None]+.35*te[:,1,None]
 if mo:
  for name,xx in [('ridge_context',X),('ridge_ledger',np.column_stack([X,te]))]:
   o=np.zeros_like(fm)
   for s in [0,1]:
    u=p['side']==s;sc,m=mo[name][s];o[u]=m.predict(np.clip(sc.transform(xx[u]),-6,6))
   scores[name]=o
 return scores

def select(p,z,score,th,kind):
 # Minimum expected paired cash across delays; robust worst-path alternative is independent.
 val=score[:,:3].min(1) if kind==0 else score[:,3];good=(val>th)&(score[:,8]>.60);k=np.flatnonzero(good);_,ix=np.unique(p['i'][k],return_index=True);sel=k[ix];r=z['req'][:,0,0].copy();r[p['i'][sel]]=p['a'][sel];return r,sel

def stats(p,sel):
 b=p['base'][sel];v=p['v'][sel];bk=p['bk'][sel];k=p['k'][sel];ok=k&bk;return ((v-b)*ok).sum(0)/100,(bk&~k).sum(0),int(((b>=500)&(v<500)&ok).sum()),int(((b<=0)&(v>0)&ok).sum())

def fitcal(m):
 p=data(m);z=prep(m);prev=data(m-1) if m>1 else None;X,cm,fm,te,c,f=state(p,z,prev);# save causal prequential local features; never train on own eval outcomes
 np.savez(T/f'local_{m}.npz',X=X,cm=cm,fm=fm,te=te);# scalar check on bounded random queries and groups
 co,fi=groups(p,float(np.median(prev['x'][:,48])) if prev is not None else .1);mat=label(p);mt=z['ts'][p['i']]+30000;rng=np.random.default_rng(m+9);checks=0
 for i in rng.choice(len(mt),min(32,len(mt)),replace=False):
  for j,w in enumerate(WIN):
   u=(co==co[i])&(mt<p['ts'][i])&(mt>=p['ts'][i]-w);assert c[i,j]==mat[u,9].sum();u=(fi==fi[i])&(mt<p['ts'][i])&(mt>=p['ts'][i]-w);assert f[i,j]==mat[u,9].sum();checks+=2
 (D/f'local_qa_{m}.json').write_text(json.dumps(dict(checks=checks,events=len(mt),support7=int((c[:,0]>0).sum()),support180=int((c[:,3]>0).sum()))));print('localcache',m,len(mt),flush=True)

def cached(m):
 with np.load(T/f'local_{m}.npz') as z:return tuple(z[k] for k in ['X','cm','fm','te'])

def gradeall(m):
 p=data(m);z=prep(m);q=R.raw(m);gg=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];X,cm,fm,te=cached(m);base=z['y'][:,0,0];bk=z['k'][:,0,0];req={'strict':z['req'][:,0,0]};gates={};rows=[]
 if m>1:
  pp=data(m-1);zz=prep(m-1);px,pc,pf,pt=cached(m-1);# use previous prequential ridge predictions if available; otherwise abstain for ridge during Feb
  mo=ridgefit(pp,px,pt);old=joblib.load(D/f'local_models_{m-1}.joblib') if m>2 else None;prior_pred=predict(pp,px,pc,pf,pt,old);cur=predict(p,X,cm,fm,te,mo)
  for name in NAMES:
   best=0;chosen=(0,1e6)
   if name in prior_pred:
    for kind in [0,1]:
     for th in [0,.025,.05,.10,.20,.35,.60,1e6]:
      _,sel=select(pp,zz,prior_pred[name],th,kind);d,lost,large,rescue=stats(pp,sel);value=float(np.min(d-2*lost));rows.append(dict(policy=name,kind=kind,threshold=th,selected=len(sel),d0=d[0],d250=d[1],d1000=d[2],lost=int(lost.sum()),lost5=large,rescue=rescue,objective=value))
      if value>best:best=value;chosen=(kind,th)
   gates[name]=chosen;req[name],_=select(p,z,cur[name],chosen[1],chosen[0]);# fixed local challenger avoids all-abstention but tested as fixed preregistered alternative
  joblib.dump(mo,D/f'local_models_{m}.joblib',compress=3)
  for name in NAMES[:3]:req[name+'_fixed'],_=select(p,z,cur[name],.10,0)
 else:
  for name in NAMES+[n+'_fixed' for n in NAMES[:3]]:req[name]=req['strict']
 pd.DataFrame(rows).to_csv(D/f'local_cal_{m}.csv',index=False);np.savez_compressed(D/f'local_requests_{m}.npz',**req);out=[];period=[];b=z['ts']//1800000;blocks=np.unique(b);ini=b<blocks[max(1,len(blocks)//4)];check=0
 for name,r in req.items():
  v,k,e,late=R.grade(q,gg,z['f'],z['s'],r);assert not late.any();check+=3*len(r)
  for l,lat in enumerate(R.LAT):
   vv=v[:,l];known=k[:,l];ts=q['t'][e[:,l]];pair=known&bk[:,l]
   for pop,mask in [('full',np.ones(len(r),bool)),('initial',ini),('wide',~ini)]:
    u=known&mask;w=u&(vv>0);lo=u&(vv<0);cc=mask&pair;out.append(dict(month=m,policy=name,lat=lat,pop=pop,n=int(mask.sum()),known=int(u.sum()),unresolved=int((mask&~known).sum()),late=0,cash=int(vv[u].sum()),wins=int(w.sum()),losses=int(lo.sum()),grosswin=int(vv[w].sum()),grossloss=int(vv[lo].sum()),delta=int((vv-base[:,l])[cc].sum()),lost=int((mask&bk[:,l]&~known).sum()),new=int((mask&~bk[:,l]&known).sum()),changed=int((mask&(r!=req['strict'])).sum()),rescue=int((cc&(base[:,l]<=0)&(vv>0)).sum()),damage=int((cc&(base[:,l]>0)&(vv<=0)).sum()),tier2=int((u&(vv>=200)).sum()),tier5=int((u&(vv>=500)).sum()),lost5=int((cc&(base[:,l]>=500)&(vv<500)).sum()),maxfill=int((ts[u]-z['ts'][u]).max())))
   df=pd.DataFrame(dict(ts=pd.to_datetime(ts[known],unit='ms'),v=vv[known],side=z['s'][known]));df['month']=df.ts.dt.to_period('M').astype(str);df['week']=df.ts.dt.to_period('W-SUN').dt.start_time;df['day']=df.ts.dt.floor('D');df['hour']=df.ts.dt.floor('h');df['win']=(df.v>0).astype(int);df['loss']=(df.v<0).astype(int);df['gw']=df.v.clip(lower=0);df['gl']=df.v.clip(upper=0)
   for grain in ['month','week','day','hour']:
    aa=df.groupby([grain,'side']).agg(trades=('v','size'),wins=('win','sum'),losses=('loss','sum'),grosswin=('gw','sum'),grossloss=('gl','sum'),cash=('v','sum')).reset_index().rename(columns={grain:'period'});aa.insert(0,'grain',grain);aa.insert(0,'lat',lat);aa.insert(0,'policy',name);period.append(aa)
 pd.DataFrame(out).to_csv(D/f'local_score_{m}.csv',index=False);pd.concat(period).to_csv(D/f'local_period_{m}.csv.gz',index=False,compression='gzip');(D/f'local_done_{m}.json').write_text(json.dumps(dict(month=m,gates=gates,regrades=check,hash=hashlib.file_digest((D/f'local_requests_{m}.npz').open('rb'),'sha256').hexdigest())));print('local',m,[(a,int(g.cash.iloc[0]),int(g.delta.iloc[0]),int(g.changed.iloc[0])) for a,g in pd.DataFrame(out).query('pop=="full" and lat==0').groupby('policy')],flush=True)
if __name__=='__main__':
 m=int(sys.argv[2]);{'cache':fitcal,'eval':gradeall}[sys.argv[1]](m)
