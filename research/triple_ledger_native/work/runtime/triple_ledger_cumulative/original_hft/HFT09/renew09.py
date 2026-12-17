# Nonlinear peak-survival and action-value challenger, with full eligible fallback exit memory.
import run09 as P
from run09 import np,pd,sys,json,C,D,R,V,B,A7,U,G,A,TARGET,WINDOWS,WEIGHTS
from pathlib import Path
import heapq,collections
import lightgbm as lgb
from sklearn.isotonic import IsotonicRegression
from sklearn.dummy import DummyClassifier
import joblib

def reg(X,y):
 return lgb.LGBMRegressor(n_estimators=80,num_leaves=15,min_child_samples=60,learning_rate=.06,max_bin=63,n_jobs=1,verbosity=-1,random_state=91).fit(X,y)
def binary(X,y):
 if np.unique(y).size<2:return DummyClassifier(strategy='constant',constant=int(y[0]) if len(y) else 0).fit(X if len(X) else np.zeros((1,X.shape[1])),y if len(y) else np.zeros(1))
 return lgb.LGBMClassifier(n_estimators=70,num_leaves=15,min_child_samples=60,learning_rate=.06,max_bin=63,n_jobs=1,verbosity=-1,random_state=92).fit(X,y)
def bp(m,X):
 if not len(X):return np.empty(0)
 y=m.predict_proba(X);return y[:,list(m.classes_).index(1)] if 1 in m.classes_ else np.zeros(len(X))
def predict(m,X):return m.predict(X) if len(X) else np.empty(0)
# Retain fast geometric variables, teacher heads, and add explicit action descriptors rather than 13 unrelated models.
DESC=np.column_stack([np.eye(A,dtype='f4'),TARGET/1000,np.array([0,.5,2,5,10]+[30]*8)/30,np.array([0]*5+[0,1]*4)]).astype('f4')
def actionX(X,ii,aa):return np.column_stack([X[ii],DESC[aa]]).astype('f4')
def target(z):
 y=z['y'];return np.column_stack([y[:,9],y[:,10],y[:,12],y[:,13],y[:,14],y[:,1]>2,y[:,1]>5,y[:,1]>10]).astype('i1')
def fitmonth(m):
 q=R.raw(m-1);g=V.gap(q);pre=A7.prefix(q);f,s,r=V.read(m-1,R.CF[0],q,g);strict=U.baseline(q,f,r);days=np.unique(q['t'][f]//86400000);a,b,c=[days[int(len(days)*x)]*86400000 for x in [.30,.70,.82]];rng=np.random.default_rng(9190+m);tc=np.load(D/f'model_{m}.npz')['tc'];pool=np.flatnonzero((q['t'][f]>=a)&(q['t'][f]<b-32000));ix=np.sort(rng.choice(pool,min(14000,len(pool)),False));z,i=P.events(q,pre,f[ix],s[ix],strict[ix]);ff,ss,jj=z['f'],z['s'],z['j'];del z;np0=0
 # All archived actual proposals in fitting interval. No evaluation-month use.
 for st in [2,3]:
  d=U.prior(q,m-1,0,f,s,r,st)
  if d is not None:
   ix,pa,_=d;zz,u=P.proposals(q,pre,f[ix],s[ix],pa,strict[ix]);ti=q['t'][zz['f']];w=(ti>=a)&(ti<b-32000);ff=np.r_[ff,zz['f'][w]];ss=np.r_[ss,zz['s'][w]];jj=np.r_[jj,zz['j'][w]];np0+=int(w.sum());del zz
 z=P.scan(q,pre,ff,ss,jj);X=P.features(z,tc,1);y=target(z);Y,k=P.labels(z);models=[];counts=[]
 for s0 in [0,1]:
  u=(z['s']==s0)&z['known'];counts.append(int(u.sum()));xx=X[u];yy=y[u];peak=[binary(xx,yy[:,h]) for h in range(8)];pv=reg(xx,np.clip(z['y'][u,0],-15,20));pt=reg(xx,z['y'][u,1]);ii,aa=np.where(k&(z['s']==s0)[:,None]);ax=actionX(X,ii,aa);av=reg(ax,Y[ii,aa,0]);at=binary(ax,Y[ii,aa,2].astype('i1'));models.append(dict(peak=peak,pv=pv,pt=pt,av=av,at=at,cal=[]))
 del z,X,y,Y,k
 # Distinct chronological forecast calibration window. Isotonic only if enough target observations.
 ix=B.pick(q,f,np.flatnonzero((q['t'][f]>=b)&(q['t'][f]<c-32000)),3500,9191+m);z,i=P.events(q,pre,f[ix],s[ix],strict[ix]);X=P.features(z,tc,1);y=target(z);cal=[]
 for s0,mod in enumerate(models):
  u=(z['s']==s0)&z['known'];xx=X[u];yy=y[u]
  for h,mo in enumerate(mod['peak']):
   p=bp(mo,xx);ok=len(p)>=100 and len(np.unique(p))>=5 and yy[:,h].sum()>=10 and (1-yy[:,h]).sum()>=10;iso=IsotonicRegression(out_of_bounds='clip').fit(p,yy[:,h]) if ok else None;mod['cal'].append(iso);cal.append(dict(side=s0,head=h,n=len(p),positive=int(yy[:,h].sum()),calibrated=bool(ok)))
 del z,X,y
 # Use pre-existing strict calibration as a separate final economic test; retain explicit fixed research variants.
 ix=B.pick(q,f,np.flatnonzero(q['t'][f]>=c),5000,9192+m);z,i=P.events(q,pre,f[ix],s[ix],strict[ix]);p,ac,t=forecast(z,tc,models,np.load(D/f'model_{m}.npz'));rows=[];best=0;gate=[1e6,1.1]
 for th,pr in [(0,.10),(.15,.15),(.30,.20),(.50,.30),(1.,.40)]:
  rr,sel,stats=P.replay(q,g,f[ix],s[ix],strict[ix],z,i,p,ac,t,th,pr,2);sc=P.score(q,g,f[ix],s[ix],strict[ix],strict[ix],rr,sel,'cal');worst=min(x['delta'] for x in sc);rows.append(dict(th=th,pr=pr,worst=worst,**sc[0]));
  if worst>best and all(x['lost']==0 and x['gain500']>=x['lost500'] for x in sc):best=worst;gate=[th,pr]
 joblib.dump(dict(models=models,gate=gate,counts=counts),D/f'nonlinear_{m}.joblib',compress=3);pd.DataFrame(cal).to_csv(D/f'nonlinear_cal_{m}.csv',index=False);pd.DataFrame(rows).to_csv(D/f'nonlinear_gate_{m}.csv',index=False);(D/f'nonlinear_fit_{m}.json').write_text(json.dumps(dict(counts=counts,actual_parent=np0,gate=gate)));print('NL FIT',m,counts,np0,gate,flush=True)

def forecast(z,tc,models,old):
 p,ac,t=P.predict(z,tc,old['co1'],old['ac1'],old['t1'],1);X=P.features(z,tc,1);n=len(X)
 for s0,mod in enumerate(models):
  u=np.flatnonzero(z['s']==s0);xx=X[u];p[u,0]=predict(mod['pv'],xx);p[u,1]=predict(mod['pt'],xx);pro=[]
  for mo,iso in zip(mod['peak'],mod['cal']):
   pp=bp(mo,xx);pro.append(iso.predict(pp) if iso is not None and len(pp) else pp)
  pp=np.array(pro).T;pp[:,1]=np.minimum(pp[:,1],pp[:,0]);pp[:,2:5]=np.minimum(np.maximum.accumulate(pp[:,2:5],axis=1),pp[:,0:1]);pp[:,5:8]=np.minimum.accumulate(pp[:,5:8],axis=1);p[u,9]=pp[:,0];p[u,10]=pp[:,1];p[u,12:15]=pp[:,2:5];p[u,15]=pp[:,5];p[u,16]=pp[:,6];p[u,17]=pp[:,7]
  ii=np.repeat(np.arange(len(u)),A);aa=np.tile(np.arange(A),len(u));ax=actionX(xx,ii,aa);ac[u,:,0]=predict(mod['av'],ax).reshape(-1,A);ac[u,:,2]=bp(mod['at'],ax).reshape(-1,A)
 return p,ac,t

def timed_choice(z,p,a,t,th,pr,adj=None):
 mark=z['x'][:,0];delta=a[:,:,0]-a[:,0:1,0];sc=delta+.5*(a[:,:,2]-a[:,0:1,2])+.12*a[:,:,4];
 # Explicit opportunity-regret: if peak remains beyond the candidate timer, penalize predicted foregone value.
 # 500ms uses P(peak>2s) as conservative lower-bound proxy; 2/5/10s use their own survival probabilities.
 future=np.zeros_like(sc);future[:,1:5]=p[:,[15,15,16,17]]
 regret=np.maximum(0,p[:,0:1]-a[:,:,0]);sc-=.25*future*regret
 # Target nomination respects probability of larger attainable peaks (not merely current profit tier).
 sc[:,5:7]-=.25*p[:,9:10]*2;sc[:,7:9]-=.25*p[:,10:11]*2;sc[:,9:11]-=.25*p[:,11:12]*3
 sc+=.15*p[:,9:10]*np.maximum(0,t[:,0:1]-5)*(TARGET[None,:]>=500)
 if adj is not None:sc+=adj
 valid=(np.arange(A)[None,:]>0)&(a[:,:,5]>=.94)&(mark[:,None]>=1)&(mark[:,None]<5)&((TARGET[None,:]==0)|(TARGET[None,:]>mark[:,None]*100+10))&(p[:,9:10]>=pr)&(sc>=th)
 ch=np.argmax(np.where(valid,sc,-1e10),axis=1);ch[~valid.any(1)]=0;return ch

def fullbook(q,g,f,s,parent,z,ii,p,ac,t,history,hi,th,pr,mode,timed=False):
 # For all previously eligible positions, record actual fallback or chosen exit after its own fill. Corrective uses full path witness only.
 n=len(f);out=parent.copy();sel=np.zeros(n,'i2');stats=np.zeros(6,'i8');pending=[];book=[collections.deque() for _ in range(2)];cor=[collections.deque() for _ in range(2)];seq=0;ver=np.zeros(n,'i4');rec=np.full(n,-1,'i4');
 for h in np.argsort(history['j'],kind='stable'):
  i=int(hi[h]);
  if rec[i]<0:rec[i]=h
 bv,bk,be,*_=U.fill(q,g,f,s,parent)
 def schedule(i,v,k,e):
  nonlocal seq
  h=rec[i];
  if h<0 or not k.all():return
  # Actual ledger: realized absolute cash, peak threshold success and elapsed exit age; not inferred action outcomes.
  mark=float(history['x'][h,0]);age=float(history['x'][h,1]);x=history['x'][h];geo=float(x[56]-x[41]);ss=int(s[i]);m=int(e.max());val=float(v.min()/100);stamp=int(ver[i]);seq+=1;heapq.heappush(pending,(m,seq,0,i,stamp,ss,(mark,age,geo,val)))
  if history['known'][h] and history['y'][h,0]>max(0,val):
   w=int(history['mat'][h]);seq+=1;heapq.heappush(pending,(max(m,w),seq,1,i,stamp,ss,(mark,age,geo,float(history['y'][h,0]),float(history['y'][h,1]))))
 for i in np.flatnonzero(rec>=0):schedule(int(i),bv[i],bk[i],be[i])
 for h in np.argsort(z['j'],kind='stable'):
  i=int(ii[h]);j=int(z['j'][h]);now=int(q['t'][j]);ss=int(s[i]);mark=float(z['x'][h,0]);age=float(z['x'][h,1]);geo=float(z['x'][h,56]-z['x'][h,41]);
  while pending and pending[0][0]<j:
   mat,_,kind,k,version,side,row=heapq.heappop(pending)
   if version!=ver[k]:continue
   (cor if kind else book)[side].append((int(q['t'][mat]),row));stats[kind]+=1
  for b0 in [book[ss],cor[ss]]:
   while b0 and now-b0[0][0]>180000:b0.popleft()
  pp=p[h:h+1].copy();aa=ac[h:h+1].copy();tt=t[h:h+1].copy();adj=np.zeros((1,A),'f4')
  for wi,w in enumerate(WINDOWS):
   sw=sv=hit=0.
   for ts,(m,ag,ge,v) in reversed(book[ss]):
    if now-ts>w:break
    wt=np.exp(-abs(m-mark)/1.5-abs(ag-age)/8-abs(ge-geo)/2);sw+=wt;sv+=wt*(v-mark);hit+=wt*(v>=5)
   if sw:
    # Actual book modifies realized continuation cash, not the optimistic peak probability denominator.
    adj[0,1:]+=WEIGHTS[wi]*.25*(sv-sw*np.clip(aa[0,1:,0]-mark,-5,5))/(sw+6);stats[2]+=1
   if mode==2:
    sw=sv=st=0.
    for ts,(m,ag,ge,v,tm) in reversed(cor[ss]):
     if now-ts>w:break
     wt=np.exp(-abs(m-mark)/1.5-abs(ag-age)/8-abs(ge-geo)/2);sw+=wt;sv+=wt*max(0,v-mark);st+=wt*tm
    if sw:
     # Positive-only teacher contributes a conditional magnitude/time suggestion, not a success probability.
     adj[0]+=.15*WEIGHTS[wi]*sv/(sw+6)*(TARGET>=500);tt[0,0]+=.25*WEIGHTS[wi]*(sv-sw*max(0,tt[0,0]-mark))/(sw+6);stats[3]+=1
  ch=int((timed_choice({'x':z['x'][h:h+1]},pp,aa,tt,th,pr,adj) if timed else P.choose({'x':z['x'][h:h+1]},pp,aa,tt,th,pr,2,adj))[0]);
  if ch:
   out[i]=z['ar'][h,ch];sel[i]=ch;ver[i]+=1;v,k,e,*_=U.fill(q,g,f[i:i+1],s[i:i+1],out[i:i+1]);schedule(i,v[0],k[0],e[0]);
 return out,sel,stats

def evaluate(m,stage,ci=0):
 q=R.raw(m);g=V.gap(q);pre=A7.prefix(q);f,s,r=V.read(m,R.CF[ci],q,g);strict=U.baseline(q,f,r);d=U.prior(q,m,ci,f,s,r,stage)
 if d is None:
  path=D.parent/'HFT08'/f'guard_req_{m}_{ci}_{stage}.npz'
  if path.exists():
   with np.load(path) as p:ix,parent,old=p['ix'],p['parent'],p['HFT06']
  else:
   # New complete blocks excluding all earlier HFT02–09 evaluated blocks (when archived indices are available).
   blocks=q['t'][f]//1800000;used=[]
   for fold,pat in [('HFT02',f'*req_{m}_{ci}_*.npz'),('HFT03',f'*req_{m}_{ci}_*.npz'),('HFT04/window',f'req_{m}_{ci}_*.npz'),('HFT05',f'*req_{m}_*.npz'),('HFT06',f'*req_{m}_{ci}_*.npz'),('HFT07',f'*req_{m}_{ci}_*.npz'),('HFT08',f'*req_{m}_{ci}_*.npz'),('HFT09',f'*req_{m}_{ci}_*.npz')]:
    if fold=='HFT05' and ci!=0:continue
    for p in (D.parent/fold).glob(pat):
     with np.load(p) as v:
      if 'ix' in v:used.extend(np.unique(blocks[v['ix']]).tolist())
   pool=np.flatnonzero(~np.isin(blocks,used));ix=B.pick(q,f,pool,1000 if ci==0 else 600,91990+m+100*ci);assert not np.isin(blocks[ix],used).any();parent,old=G.newparent(q,g,f,s,r,ix,m,pre)
 else:ix,parent,old=d
 ff,ss,bb=f[ix],s[ix],strict[ix];z,ii=P.proposals(q,pre,ff,ss,parent,bb);history,hi=P.events(q,pre,ff,ss,parent);mod=np.load(D/f'model_{m}.npz');nl=joblib.load(D/f'nonlinear_{m}.joblib');p,ac,t=forecast(z,mod['tc'],nl['models'],mod);p0,a0,t0=P.predict(z,mod['tc'],mod['co1'],mod['ac1'],mod['t1'],1);rows=[];zero=np.zeros(len(ix),'i2');out=dict(ix=ix,parent=parent,strict=bb,HFT06=old);fore=[]
 for nm,pp in [('ridge',p0),('nonlinear',p)]:
  u=z['known'];y=z['y'];fore.append(dict(model=nm,n=int(u.sum()),peak_mae=float(np.abs(pp[u,0]-y[u,0]).sum()),time_mae=float(np.abs(pp[u,1]-y[u,1]).sum()),tail_brier=float(((pp[u,9]-y[u,9])**2).sum()),pred5=float(pp[u,9].sum()),obs5=float(y[u,9].sum()),pred7=float(pp[u,10].sum()),obs7=float(y[u,10].sum())))
 for nm,rr in [('strict',bb),('HFT06',old),('HFT07',parent)]:rows+=P.score(q,g,ff,ss,bb,parent,rr,zero,nm)
 for nm,pp,aa,tt,th,pr,mode in [('ridge',p0,a0,t0,.15,.15,0),('nonlinear',p,ac,t,.15,.15,0),('actual_full',p,ac,t,.15,.15,1),('dual_full',p,ac,t,.15,.15,2),('nl_cal',p,ac,t,*nl['gate'],0)]:
  rr,sel,st=fullbook(q,g,ff,ss,parent,z,ii,pp,aa,tt,history,hi,float(th),float(pr),mode) if mode else P.replay(q,g,ff,ss,parent,z,ii,pp,aa,tt,float(th),float(pr),2);out[nm]=rr;out[nm+'_act']=sel;rows+=P.score(q,g,ff,ss,bb,parent,rr,sel,nm,st)
 # Lifespan-specific challenger: uses peak-time survival in action economics, not only tail probability.
 for nm,mode in [('timed',0),('timed_dual',2)]:
  if mode:rr,sel,st=fullbook(q,g,ff,ss,parent,z,ii,p,ac,t,history,hi,.15,.15,mode,True)
  else:
   ch=timed_choice(z,p,ac,t,.15,.15);rr=parent.copy();sel=zero.copy();rr[ii]=z['ar'][np.arange(len(ii)),ch];sel[ii]=ch;rr[ii[ch==0]]=parent[ii[ch==0]];st=np.zeros(6,'i8')
  out[nm]=rr;out[nm+'_act']=sel;rows+=P.score(q,g,ff,ss,bb,parent,rr,sel,nm,st)
 tag=f'{m}_{ci}_{stage}';np.savez_compressed(D/f'nl_req_{tag}.npz',**out);pd.DataFrame(rows).assign(month=m,ci=ci,stage=stage,anchors=len(ii),hist=len(hi)).to_csv(D/f'nl_score_{tag}.csv',index=False);pd.DataFrame(fore).assign(month=m,ci=ci,stage=stage).to_csv(D/f'nl_forecast_{tag}.csv',index=False);(D/f'nl_qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),anchors=len(ii),history=len(hi),sha=R.sha(D/f'nl_req_{tag}.npz'))));print('NL EVAL',tag,len(ix),len(ii),len(hi),flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);fitmonth(m) if sys.argv[2]=='fit' else evaluate(m,int(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else 0)
