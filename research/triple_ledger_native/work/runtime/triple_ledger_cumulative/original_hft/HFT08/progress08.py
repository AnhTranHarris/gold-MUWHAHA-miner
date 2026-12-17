import run08 as U
import numpy as np,pandas as pd,ctypes as C,json,sys,collections,heapq
D,R,V,B,A7=U.D,U.R,U.V,U.B,U.A7;U.A=81;U.F=90;U.L=C.CDLL(str(D/'progression.so'));U.L.anchors.argtypes=[U.Q,U.I,U.Q,U.Q,U.I,U.Q,U.Q];U.L.scan.argtypes=[U.Q,U.I,U.Q,U.Q,U.Q,U.Q,U.I]+[U.Q]*13;A=81;LAT=U.LAT;act=np.arange(A);cush=(act-1)//8%5;hori=(act-1)//2%4
# All forecasts are from observed crossings. Parent request used only to determine whether the position is still open at the event.
def events(q,pre,f,s,base,source=False):
 an=U.anchors(q,f,s,base if source else None);i,k=np.where(an>=0);j=an[i,k];
 if not source:
  rt=np.where(base>=0,q['t'][np.maximum(base,0)],q['t'][f]-base-1);u=q['t'][j]<=rt[i];i=i[u];k=k[u];j=j[u]
 z=U.scan(q,pre,f[i],s[i],j,base[i] if source else None);return z,i,k

def labels(z,bv,bk):
 v=z['val'];k=z['k'].all(2)&bk.all(1)[:,None];d=(v-bv[:,None]).min(2)/100.;hit=z['cross'][:,:,None].astype(bool)&(v>=z['tar'][:,:,None])&z['k'].astype(bool);p=hit@np.array([.45,.35,.20]);big=(v>=500);gain=(big.astype('f4')-(bv[:,None]>=500).astype('f4')).mean(2);damage=np.maximum(0,-d);imm=(v-v[:,0:1]).min(2)/100.;Y=np.stack([np.clip(d,-15,15),p,gain,np.minimum(damage,15),k.astype('f4'),np.clip(imm,-15,15),(v.min(2)>=500).astype('f4')],2).astype('f4');return k,Y

def fit(z,bv,bk,tc,kind):
 X=U.design(z,tc,kind);k,Y=labels(z,bv,bk);out=[];counts=[]
 for s in [0,1]:
  uu=(z['s']==s)&(z['stage']>=0);po=np.zeros((X.shape[1],A,7),'f4')
  for a in range(1,A):
   w=uu&k[:,a];po[:,a]=V.ridge(X[w],Y[w,a]);po[:,a,4]=V.ridge(X[uu],Y[uu,a,4:5])[:,0]
  for st in range(5):
   u=uu&(z['stage']==st);co=po.copy();n=int(u.sum());counts.append(n)
   if n>=100:
    weight=n/(n+300.)
    for a in range(1,A):
     w=u&k[:,a];t=V.ridge(X[w],Y[w,a]);t[:,4]=V.ridge(X[u],Y[u,a,4:5])[:,0];co[:,a]=(1-weight)*po[:,a]+weight*t
   out.append(co)
 return np.array(out),counts

def pred(z,tc,co,kind):
 X=U.design(z,tc,kind);p=np.zeros((len(X),A,7),'f4');gr=z['s']*5+z['stage']
 for g in range(10):
  u=gr==g;p[u]=(X[u]@co[g].reshape(X.shape[1],-1)).reshape(-1,A,7)
 p[:,:,[1,4,6]]=np.clip(p[:,:,[1,4,6]],0,1);return p

def choose(z,p,th,pr,mode=0,pen=.5,onlyhigh=True,adj=None):
 mark=z['x'][:,0];score=np.minimum(p[:,:,0],p[:,:,5])+.0 # compare both parent and immediate economics
 score=score+pen*p[:,:,2]-.12*np.maximum(0,p[:,:,3]);prob=p[:,:,1].copy()
 if adj is not None:score+=adj;prob=np.clip(prob+adj*.5,0,1)
 valid=(act[None,:]>0)&(z['tar']>=300)&(z['tar']>mark[:,None]*100+10)&(z['x'][:,1,None]<26)&(p[:,:,4]>=.93)&(mark[:,None]>= (2 if onlyhigh else 1))
 if mode==1:valid&=cush[None,:]==1
 if mode==2:valid&=cush[None,:]==3
 if mode==3:valid&=cush[None,:]==4
 if mode==4:valid&=cush[None,:]>=3
 valid&=(score>=th)&(prob>=pr);a=np.argmax(np.where(valid,score,-1e9),1);a[~valid.any(1)]=0;return a.astype('i2'),prob[np.arange(len(a)),a]

def commit(q,pre,f,s,parent,z,ix,p,tc,co,kind,th,pr,mode,pen,high,renew=False,veto=False):
 # Earliest qualified proposal at each original tier event. No use of subsequent fills for selection.
 a,cf=choose(z,p,th,pr,mode,pen,high);out=parent.copy();sel=np.zeros(len(f),'i2');conf=np.zeros(len(f),'f4');anchor=np.full(len(f),-1,'i4');nxt=np.full(len(f),-1,'i4');target=np.zeros(len(f),'i4');progress=np.zeros(len(f),'i2');done=set();rtime=lambda r,ff: q['t'][r] if r>=0 else q['t'][ff]-r-1
 for h in np.argsort(z['j'],kind='stable'):
  i=int(ix[h]);ac=int(a[h]);
  if not ac or i in done:continue
  done.add(i);req=int(z['req'][h,ac]);
  if veto and rtime(req,f[i])<=rtime(parent[i],f[i]):continue
  out[i]=req;sel[i]=ac;conf[i]=cf[h];anchor[i]=z['j'][h];target[i]=z['tar'][h,ac];
  if z['cross'][h,ac] and req>z['j'][h]:nxt[i]=req
 # At a newly observed higher-target crossing, reforecast before sending close, using same independent target model.
 if renew:
  for loop in range(3):
   i=np.flatnonzero(nxt>=0)
   if not len(i):break
   zz=U.scan(q,pre,f[i],s[i],nxt[i]);pp=pred(zz,tc,co,kind);aa,cc=choose(zz,pp,th,pr,mode,pen,high);rr=nxt[i].copy();nxt[i]=-1
   for h,j in enumerate(i):
    ac=int(aa[h]);
    if not ac or zz['tar'][h,ac]<=target[j]:continue
    req=int(zz['req'][h,ac]);out[j]=req;progress[j]+=1;target[j]=zz['tar'][h,ac];sel[j]=ac;conf[j]=cc[h];
    if zz['cross'][h,ac] and req>rr[h]:nxt[j]=req
 return out,sel,conf,anchor,target,progress

def train(m):
 q=R.raw(m-1);g=V.gap(q);pre=A7.prefix(q);f,s,r=V.read(m-1,R.CF[0],q,g);br=U.baseline(q,f,r);days=np.unique(q['t'][f]//86400000);a,b,c=[days[int(len(days)*x)]*86400000 for x in [.30,.65,.82]];rng=np.random.default_rng(8180+m);sf,ss,sr=V.read(m-1,'source',q,g);pool=np.flatnonzero(q['t'][sf]<a-32000);ix=np.sort(rng.choice(pool,min(5000,len(pool)),False));end=sf[ix]+sr[ix]+1;z,i,k=events(q,pre,sf[ix],ss[ix],end,True);tc,nt=U.teacher(q,z,end[i]);del z
 pool=np.flatnonzero((q['t'][f]>=a)&(q['t'][f]<b-32000));ix=np.sort(rng.choice(pool,min(18000,len(pool)),False));z,i,k=events(q,pre,f[ix],s[ix],br[ix]);bv,bk,*_=U.fill(q,g,f[ix],s[ix],br[ix]);co0,n0=fit(z,bv[i],bk[i],tc,0);co1,n1=fit(z,bv[i],bk[i],tc,1);del z
 # Prior-month calibration uses actual observed tier-crossing population rather than timer-only exit requests.
 ix=B.pick(q,f,np.flatnonzero(q['t'][f]>=c),6500,8181+m);ff=f[ix];ss=s[ix];base=br[ix];z,i,k=events(q,pre,ff,ss,base);pp=pred(z,tc,co1,1);rows=[];best=-1e20;gate=[1e6,1.1,0,.5,1]
 for th,pr in [(0,.10),(.05,.15),(.15,.20),(.30,.30),(.50,.40),(1e6,1.1)]:
  for high in [True,False]:
   req,sel,cf,_,_,_=commit(q,pre,ff,ss,base,z,i,pp,tc,co1,1,th,pr,0,.5,high);sc=U.report(q,g,ff,ss,base,req,sel,cf,np.zeros(6,'i8'),'cal');worst=min(x['delta'] for x in sc);rows.append(dict(th=th,pr=pr,high=high,worst=worst,**sc[0]));
   if worst>best and max(x['lost'] for x in sc)==0 and all(x['gain500']>=x['lost500'] for x in sc):best=worst;gate=[th,pr,0,.5,int(high)]
 np.savez_compressed(D/f'progress_model_{m}.npz',teacher=tc,co0=co0,co1=co1,gate=gate);pd.DataFrame(rows).to_csv(D/f'progress_cal_{m}.csv',index=False);(D/f'progress_fit_{m}.json').write_text(json.dumps(dict(teacher=nt,actual=n1,cal_n=len(ix),gate=gate)));print('PROGRESS FIT',m,nt,n1,gate,flush=True)

def evaluate(m,ci,stage):
 q=R.raw(m);g=V.gap(q);pre=A7.prefix(q);f,s,r=V.read(m,R.CF[ci],q,g);br=U.baseline(q,f,r);data=U.prior(q,m,ci,f,s,r,stage);mod=np.load(D/f'progress_model_{m}.npz');tc=mod['teacher'];co0=mod['co0'];co1=mod['co1'];
 if data is None:
  block=q['t'][f]//1800000;used=[]
  for folder,pattern in [('HFT07',f'*req_{m}_{ci}_*.npz'),('HFT06',f'*req_{m}_{ci}_*.npz'),('HFT04/window',f'req_{m}_{ci}_*.npz')]+([('HFT05',f'*req_{m}_*.npz')] if ci==0 else []):
   for path in (D.parent/folder).glob(pattern):
    with np.load(path) as a:
     if 'ix' in a:used.extend(np.unique(block[a['ix']]).tolist())
  pool=np.flatnonzero(~np.isin(block,used));ix=B.pick(q,f,pool,5000 if ci==0 else 2500,81880+m+100*ci);parent=br[ix];old=parent.copy()
 else:ix,parent,old=data
 ff=f[ix];ss=s[ix];z,i,k=events(q,pre,ff,ss,parent);pp0=pred(z,tc,co0,0);pp1=pred(z,tc,co1,1);rows=[];out={'ix':ix,'parent':parent,'HFT06':old,'strict':br[ix]};zero=np.zeros(len(ix),'i2');stats0=np.zeros(6,'i8');rows+=U.report(q,g,ff,ss,br[ix],parent,zero,zero,stats0,'parent');rows+=U.report(q,g,ff,ss,br[ix],old,zero,zero,stats0,'HFT06');rows+=U.report(q,g,ff,ss,br[ix],br[ix],zero,zero,stats0,'strict');gt=mod['gate'];
 specs=[('native',pp0,co0,0,.05,.15,0,.5,True,False,False),('ledger',pp1,co1,1,.05,.15,0,.5,True,False,False),('fixed15',pp1,co1,1,.05,.15,1,.5,True,False,False),('vol_adapt',pp1,co1,1,.05,.15,2,.5,True,False,False),('quantile_adapt',pp1,co1,1,.05,.15,3,.5,True,False,False),('multi_adapt',pp1,co1,1,.05,.15,4,.5,True,False,False),('renew',pp1,co1,1,.05,.15,0,.5,True,True,False),('veto',pp1,co1,1,.05,.15,0,.5,True,False,True),('calibrated',pp1,co1,1,float(gt[0]),float(gt[1]),int(gt[2]),float(gt[3]),bool(gt[4]),False,False)]
 for nm,p,co,kind,th,pr,mode,pen,high,renew,veto in specs:
  rr,sel,conf,an,tar,pg=commit(q,pre,ff,ss,parent,z,i,p,tc,co,kind,th,pr,mode,pen,high,renew,veto);out[nm]=rr;out[nm+'_act']=sel;out[nm+'_anchor']=an;out[nm+'_target']=tar;out[nm+'_progress']=pg;rr0=U.report(q,g,ff,ss,br[ix],rr,sel,conf,stats0,nm);rp=U.report(q,g,ff,ss,parent,rr,sel,conf,stats0,nm);
  for x,y in zip(rr0,rp):x.update(parent_delta=y['delta'],parent_lost5=y['lost500'],parent_gain5=y['gain500'],progress=int(pg.sum()))
  rows+=rr0
 # Independently verify labels and causal feature prefix on sample. Compare all requests against strict deadline, report separately.
 checks=0
 for h in np.random.default_rng(8810+m+stage).choice(len(i),min(16,len(i)),False):
  j=int(z['j'][h]);sub=U.scan(q[:j+1],tuple(x[:j+1] for x in pre),z['f'][h:h+1],z['s'][h:h+1],z['j'][h:h+1]);np.testing.assert_allclose(sub['x'][0],z['x'][h],rtol=1e-5,atol=1e-6);checks+=U.F
  for ac in range(A):
   v,k,e,age,cv=U.fill(q,g,z['f'][h:h+1],z['s'][h:h+1],z['req'][h:h+1,ac]);np.testing.assert_array_equal(k[0],z['k'][h,ac]);np.testing.assert_array_equal(v[0,k[0]],z['val'][h,ac,k[0]]);checks+=3
 # Conditional forecast evidence by stage and cushion, no economic action selection.
 fore=[];y=z['cross'][:,:,None].astype(bool)&(z['val']>=z['tar'][:,:,None])&z['k'].astype(bool)
 for st in range(4):
  for cm in range(5):
   ac=1+cm*8+6 # next target, remaining life, tight protection floor
   u=z['stage']==st;v=y[u,ac];cr=z['cross'][u,ac].astype(bool);ok=z['k'][u,ac].astype(bool);pr=pp1[u,ac,1];fore.append(dict(stage=st,cushion=cm,n=int(u.sum()),cross=int(cr.sum()),pred=float(pr.sum()),weighted_hit=float((v@np.array([.45,.35,.20])).sum()),known_cross=int((cr&ok[:,2]).sum()),hit1000=int(v[:,2].sum())))
 tag=f'{m}_{ci}_{stage}';np.savez_compressed(D/f'progress_req_{tag}.npz',**out);pd.DataFrame(rows).assign(month=m,ci=ci,stage=stage,anchors=len(i)).to_csv(D/f'progress_score_{tag}.csv',index=False);pd.DataFrame(fore).assign(month=m,ci=ci,pop=stage).to_csv(D/f'progress_forecast_{tag}.csv',index=False);(D/f'progress_qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),anchors=len(i),checks=checks,sha=R.sha(D/f'progress_req_{tag}.npz'))));print('PROGRESS EVAL',tag,len(ix),len(i),flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);train(m) if sys.argv[2]=='fit' else evaluate(m,int(sys.argv[2]),int(sys.argv[3]))
