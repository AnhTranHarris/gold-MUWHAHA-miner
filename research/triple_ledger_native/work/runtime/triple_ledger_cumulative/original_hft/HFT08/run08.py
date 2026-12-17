import os,sys,pathlib,ctypes as C,json,collections,heapq,hashlib
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'HFT07'));import run07 as A7, persistence07 as S7
R,V,B,P=A7.R,A7.V,A7.B,A7.P;ptr=A7.ptr;A=65;F=88;LAT=[0,250,1000];T=[100,200,300,500,700,1000,1500];W=[7000,14000,45000,180000];L=C.CDLL(str(D/'hierarchy.so'));Q=C.c_void_p;I=C.c_int;L.anchors.argtypes=[Q,I,Q,Q,I,Q,Q];L.scan.argtypes=[Q,I,Q,Q,Q,Q,I]+[Q]*13
# All arrays kept alive through native calls.
def scan(q,pre,f,s,j,stop=None):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');j=np.ascontiguousarray(j,'i4');n=len(f);stop=None if stop is None else np.ascontiguousarray(stop,'i4');x=np.zeros((n,F),'f4');tar=np.zeros((n,A),'i4');req=np.zeros_like(tar);fo=np.full((n,A,3),-1,'i4');val=np.zeros_like(fo);k=np.zeros(fo.shape,'u1');cross=np.zeros((n,A),'u1');arr=np.full((n,A),-1,'i4');wit=np.full(n,-1,'i4');stage=wit.copy();args=(*pre,x,tar,req,fo,val,k,cross,arr,wit,stage);L.scan(ptr(q),len(q),ptr(f),ptr(s),ptr(j),ptr(stop) if stop is not None else None,n,*map(ptr,args));return dict(f=f,s=s,j=j,x=x,tar=tar,req=req,fo=fo,val=val,k=k,cross=cross,arr=arr,wit=wit,stage=stage)
def anchors(q,f,s,stop=None):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');stop=None if stop is None else np.ascontiguousarray(stop,'i4');out=np.full((len(f),4),-1,'i4');L.anchors(ptr(q),len(q),ptr(f),ptr(s),len(f),ptr(stop) if stop is not None else None,ptr(out));return out
def fill(q,g,f,s,req):
 tr=req>=0;rt=np.where(tr,q['t'][np.maximum(req,0)],q['t'][f]-req-1);st=np.where(tr,req+1,np.searchsorted(q['t'],rt,side='right'));assert np.all(rt-q['t'][f]<=26500);e=np.stack([np.maximum(st,np.searchsorted(q['t'],rt+l)) for l in LAT],1);ee=np.minimum(e,len(q)-1);age=q['t'][ee]-q['t'][f,None];covered=(e<len(q))&(g[ee]==g[f,None]);ok=covered&(age<30000);v=np.where(s[:,None]==0,q['b'][ee]-q['a'][f,None]-2,q['b'][f,None]-q['a'][ee]-2);return v,ok,e,age,covered
def base(z):
 x=z['x'].copy();x[:,1]/=15;x[:,5]/=5;x[:,8]/=15;x[:,11]/=6;x[:,12:16]/=5;d=x[:,16:76].reshape(-1,12,5);d[:,:,2:4]=np.log1p(d[:,:,2:4]);u=np.tanh(x);return np.ascontiguousarray(np.column_stack([np.ones(len(u)),u,u[:,[0,1,2,3,4,5,6,7,8,84,85]]**2,u[:,0:1]*u[:,[1,4,5,6,7,26,31,41,56,61,66,71,84,85]],u[:,[26,31,41,56]]*u[:,[27,32,42,57]]]),'f4')
def teacher(q,z,recorded):
 X=base(z);v=np.where(z['s']==0,q['b'][recorded]-q['a'][z['f']]-2,q['b'][z['f']]-q['a'][recorded]-2);dt=q['t'][recorded]-q['t'][z['j']];u=(z['stage']>=0)&(v>0)&(dt>0);y=np.column_stack([(v>=t)&(dt<=h) for t in [200,300,500,700] for h in [1000,3000,7000,30000]]).astype('f4');return np.array([V.ridge(X[u&(z['s']==s)],y[u&(z['s']==s)]) for s in [0,1]]),int(u.sum())
def design(z,tc,kind):
 X=base(z);p=np.clip(np.einsum('nf,nfk->nk',X,tc[z['s']]),0,1);return np.ascontiguousarray(np.column_stack([X,p]) if kind else X,'f4')
def labels(z):
 k=z['k'].all(2)&z['k'][:,0].all(1)[:,None];v=z['val'];d=(v-v[:,0:1]).min(2)/100.;hit=z['cross'][:,:,None].astype(bool)&(v>=z['tar'][:,:,None])&z['k'].astype(bool);p=hit@np.array([.45,.35,.20]);big=(v>=500);gain=(big.astype('f4')-big[:,0:1].astype('f4')).mean(2);loss=np.maximum(0,-d);Y=np.stack([np.clip(d,-15,15),p,gain,np.minimum(loss,15),k.astype('f4'),(v.min(2)>=500).astype('f4')],2).astype('f4');return k,Y
# Side-specific fit with shrinkage toward side-level coefficients for rare tier states.
def fit(z,tc,kind):
 X=design(z,tc,kind);k,Y=labels(z);C0=[];counts=[]
 for s in [0,1]:
  uu=(z['s']==s)&(z['stage']>=0);po=np.zeros((X.shape[1],A,6),'f4');
  for a in range(1,A):
   w=uu&k[:,a];po[:,a]=V.ridge(X[w],Y[w,a]);po[:,a,4]=V.ridge(X[uu],Y[uu,a,4:5])[:,0]
  for st in range(5):
   u=uu&(z['stage']==st);co=po.copy();n=int(u.sum());counts.append(n)
   if n>=100:
    weight=n/(n+400.)
    for a in range(1,A):
     w=u&k[:,a];t=V.ridge(X[w],Y[w,a]);t[:,4]=V.ridge(X[u],Y[u,a,4:5])[:,0];co[:,a]=(1-weight)*po[:,a]+weight*t
   C0.append(co)
 return np.array(C0),counts
def predict(z,tc,co,kind):
 X=design(z,tc,kind);p=np.zeros((len(X),A,6),'f4');gr=z['s']*5+z['stage'];
 for i in range(10):
  u=gr==i;p[u]=(X[u]@co[i].reshape(X.shape[1],-1)).reshape(-1,A,6)
 p[:,:,[1,4,5]]=np.clip(p[:,:,[1,4,5]],0,1);return p
# Actual/corrective memories matched by side, current tier, action family, age and mark. Actual fallback records separate.
def replay(q,z,p,threshold,prob,mode,cushmode=2,penalty=.15):
 n=len(z['f']);out=z['j'].copy();sel=np.zeros(n,'i2');conf=np.zeros(n,'f4');stats=np.zeros(6,'i8');pending=[];books=[collections.deque() for _ in range(10)];cor=[collections.deque() for _ in range(10)];seq=0;g=z['s']*5+z['stage'];order=np.argsort(z['j'],kind='stable');k,Y=labels(z);mark=z['x'][:,0];age=z['x'][:,1];target=z['tar'];action=np.arange(A);c=(action-1)//8%4;h=(action-1)//2%4
 for i in order:
  if z['stage'][i]<0:continue
  j=int(z['j'][i]);now=int(q['t'][j]);gg=int(g[i]);
  while pending and pending[0][0]<j:
   mat,_,is_c,gr,rec=heapq.heappop(pending);(cor if is_c else books)[gr].append((int(q['t'][mat]),rec));stats[1 if is_c else 0]+=1
  for book in [books[gg],cor[gg]]:
   while book and now-book[0][0]>180000:book.popleft()
  pr=p[i,:,1].copy();score=p[i,:,0]+penalty*p[i,:,2]-.10*np.maximum(0,p[i,:,3]);valid=(action>0)&(target[i]>=300)&(target[i]>mark[i]*100+10)&(p[i,:,4]>=.94)&(mark[i]>=.5)&(age[i]<26.0)
  if cushmode==0:valid&=c==0
  if cushmode==1:valid&=c==1
  if mode>=2:
   # probability residual from chosen action; positive-only corrective suggests attainable expansion, not denominator.
   for a in np.flatnonzero(valid&(score>=threshold-.20)):
    for wi,w in enumerate(W):
     weight=[.4,.3,.2,.1][wi];sm=sy=0.
     for ts,(aa,mm,ag,hit,v) in reversed(books[gg]):
      if now-ts>w:break
      if aa!=a:continue
      wt=np.exp(-abs(mm-mark[i]))*np.exp(-abs(ag-age[i])/5);sm+=wt;sy+=wt*(hit-pr[a])
     if sm:pr[a]+=weight*sy/(sm+8);score[a]+=.25*weight*sy/(sm+8);stats[2]+=1
     if mode==3:
      sw=sv=0.
      for ts,(aa,mm,ag,hit,v) in reversed(cor[gg]):
       if now-ts>w:break
       if aa!=a:continue
       wt=np.exp(-abs(mm-mark[i]))*np.exp(-abs(ag-age[i])/5);sw+=wt;sv+=wt*min(1,v/5)
      if sw:score[a]+=.1*weight*sv/(sw+8);stats[3]+=1
  valid&=(pr>=prob)&(score>=threshold);a=int(np.argmax(np.where(valid,score,-1e9))) if valid.any() else 0;sel[i]=a;out[i]=z['req'][i,a];conf[i]=pr[a] if a else 0
  if mode>=2:
   if z['k'][i,a].all():
    mat=int(z['fo'][i,a].max());seq+=1;heapq.heappush(pending,(mat,seq,False,gg,(a,mark[i],age[i],Y[i,a,1],z['val'][i,a].min()/100.)))
   if mode==3 and z['wit'][i]>=0 and z['k'][i,a].all():
    v=z['val'][i].min(1);ok=k[i]&(Y[i,:,1]>.99)&(v>max(0,v[a]));ok[0]=False
    if ok.any():
     b=int(np.argmax(np.where(ok,v,-1e9)));seq+=1;heapq.heappush(pending,(int(z['wit'][i]),seq,True,gg,(b,mark[i],age[i],1.,v[b]/100.)))
 return out,sel,conf,stats

def baseline(q,f,r):
 rr=f+np.maximum(r,0);safe=np.minimum(rr,len(q)-1);return np.where((r>0)&(rr<len(q))&(q['t'][safe]-q['t'][f]<26500),rr,-26501).astype('i4')
def prior(q,m,ci,f,s,r,stage):
 if stage in [2,3]:
  name=f'{"persist" if stage==2 else "widen"}_req_{m}_{ci}_{stage}.npz';p=A7.D/name
  if p.exists():
   with np.load(p) as a:return a['ix'],a['persist_fixed_profit'],a['HFT06_fixed']
 return None

def subset(q,pre,f,s,req,stop=None):
 good=(req>=0)&(req>f)&(req<len(q));safe=np.clip(req,0,len(q)-1);mark=np.where(s==0,q['b'][safe]-q['a'][f]-2,q['b'][f]-q['a'][safe]-2);u=np.flatnonzero(good&(mark>=50)&(q['t'][safe]-q['t'][f]<26500)&(pre[2][safe]<=f));return u,scan(q,pre,f[u],s[u],req[u],None if stop is None else stop[u])

def train(m):
 q=R.raw(m-1);gap=V.gap(q);pre=A7.prefix(q);f,s,r=V.read(m-1,R.CF[0],q,gap);days=np.unique(q['t'][f]//86400000);a,b,c=[days[int(len(days)*x)]*86400000 for x in [.30,.65,.82]];rng=np.random.default_rng(8080+m);sf,ss,sr=V.read(m-1,'source',q,gap);pool=np.flatnonzero(q['t'][sf]<a-32000);ix=np.sort(rng.choice(pool,min(4500,len(pool)),False));ff=sf[ix];si=ss[ix];end=ff+sr[ix]+1;an=anchors(q,ff,si,end);i,j=np.where(an>=0);z=scan(q,pre,ff[i],si[i],an[i,j],end[i]);tc,nt=teacher(q,z,end[i]);del z
 # Train on both the first tier-crossing distribution and observed strict-reference exit requests, preceding-month only.
 br=baseline(q,f,r);pool=np.flatnonzero((q['t'][f]>=a)&(q['t'][f]<b-32000));ix=np.sort(rng.choice(pool,min(14000,len(pool)),False));ff=f[ix];si=s[ix];an=anchors(q,ff,si);i,j=np.where(an>=0);ff0=ff[i];ss0=si[i];jj=an[i,j];u,zz=subset(q,pre,ff,si,br[ix]);z=scan(q,pre,np.r_[ff0,ff[u]],np.r_[ss0,si[u]],np.r_[jj,br[ix][u]]);del zz;co0,n0=fit(z,tc,0);co1,n1=fit(z,tc,1);del z
 # Final chronological calibration on actual positive observed exits; choose independent fixed threshold by worst paired cash with tier protection.
 ix=np.flatnonzero((q['t'][f]>=c));ix=B.pick(q,f,ix,6000,8081+m);u,z=subset(q,pre,f[ix],s[ix],br[ix]);pp=predict(z,tc,co1,1);rows=[];best=-1e9;gate=[.15,.25];
 for th,pr in [(0,.15),(.05,.20),(.15,.25),(.30,.35),(.50,.45),(1e6,1.1)]:
  req,sel,cf,stats=replay(q,z,pp,th,pr,1,2,1.0);v,k,e,age,cov=fill(q,gap,z['f'],z['s'],req);bv,bk,*_=fill(q,gap,z['f'],z['s'],z['j']);common=k&bk;dd=np.where(common,v-bv,0).sum(0);tier=np.where(common,(v>=500).astype('i4')-(bv>=500).astype('i4'),0).sum(0);lost=(bk&~k).sum(0);rows.append(dict(th=th,pr=pr,n=len(u),selected=int((sel>0).sum()),d0=int(dd[0]),d250=int(dd[1]),d1000=int(dd[2]),tier5=int(tier[0]),lost=int(lost.sum())));score=dd.min();
  if score>best and not lost.any() and tier.min()>=0:best=score;gate=[th,pr]
 np.savez_compressed(D/f'model_{m}.npz',teacher=tc,co0=co0,co1=co1,gate=gate);pd.DataFrame(rows).to_csv(D/f'cal_{m}.csv',index=False);(D/f'fit_{m}.json').write_text(json.dumps(dict(teacher=nt,actual=n1,cal_n=len(u),gate=gate)));print('FIT',m,nt,n1,gate,flush=True)

def report(q,g,f,s,base,req,sel,conf,stats,name):
 v,k,e,age,cov=fill(q,g,f,s,req);bv,bk,*_=fill(q,g,f,s,base);out=[]
 for l,lat in enumerate(LAT):
  u=k[:,l]&bk[:,l];w=v[:,l];b=bv[:,l];ok=k[:,l];d=dict(policy=name,lat=lat,n=len(f),known=int(ok.sum()),baseknown=int(bk[:,l].sum()),cash=int(w[ok].sum()),base=int(b[bk[:,l]].sum()),delta=int((w-b)[u].sum()),lost=int((bk[:,l]&~ok).sum()),new=int((~bk[:,l]&ok).sum()),late=int((cov[:,l]&~ok).sum()),unresolved=int((~cov[:,l]).sum()),maxfill=int(age[ok,l].max()) if ok.any() else 0,selected=int((sel>0).sum()),grosswin=int(w[ok&(w>0)].sum()),grossloss=int(w[ok&(w<=0)].sum()),actual=int(stats[0]),corrective=int(stats[1]),actual_matches=int(stats[2]),corrective_matches=int(stats[3]));
  for t in [100,200,300,500,700]:d[f'lost{t}']=int((u&(b>=t)&(w<t)).sum());d[f'gain{t}']=int((u&(b<t)&(w>=t)).sum());d[f'count{t}']=int((ok&(w>=t)).sum())
  out.append(d)
 return out

def evaluate(m,ci,stage):
 q=R.raw(m);g=V.gap(q);pre=A7.prefix(q);f,s,r=V.read(m,R.CF[ci],q,g);br=baseline(q,f,r);data=prior(q,m,ci,f,s,r,stage);mod=np.load(D/f'model_{m}.npz');tc=mod['teacher'];
 if data is None:
  # New disjoint chronological blocks, use strict baseline as new independent control. No claim of HFT07 comparison.
  blocks=q['t'][f]//1800000;used=[]
  for folder,pattern in [('HFT07',f'*req_{m}_{ci}_*.npz'),('HFT06',f'*req_{m}_{ci}_*.npz'),('HFT04/window',f'req_{m}_{ci}_*.npz')]+([('HFT05',f'*req_{m}_*.npz')] if ci==0 else []):
   for path in (D.parent/folder).glob(pattern):
    with np.load(path) as a:
     if 'ix' in a:used.extend(np.unique(blocks[a['ix']]).tolist())
  pool=np.flatnonzero(~np.isin(blocks,used));ix=B.pick(q,f,pool,6000 if ci==0 else 3000,80880+m+100*ci);parent=br[ix];old=parent.copy()
 else:ix,parent,old=data
 ff=f[ix];ss=s[ix];u,z=subset(q,pre,ff,ss,parent);pp0=predict(z,tc,mod['co0'],0);pp1=predict(z,tc,mod['co1'],1);rows=[];out={'ix':ix,'parent':parent,'HFT06':old,'strict':br[ix]};zero=np.zeros(len(ix),'i2');stats0=np.zeros(6,'i8');
 for nm,req in [('parent',parent),('HFT06',old),('strict',br[ix])]:rows+=report(q,g,ff,ss,br[ix],req,zero,zero,stats0,nm)
 for nm,pp,th,pr,mode,cm,pen in [('native',pp0,.05,.20,1,2,.15),('ledger',pp1,.05,.20,1,2,.15),('zero_cushion',pp1,.05,.20,1,0,.15),('fixed15',pp1,.05,.20,1,1,.15),('protected',pp1,.15,.25,1,2,1.0),('actual',pp1,.05,.20,2,2,.15),('dual',pp1,.05,.20,3,2,.15),('calibrated',pp1,*mod['gate'],1,2,1.0)]:
  req,sel,conf,stats=replay(q,z,pp,th,pr,mode,cm,pen);rr=parent.copy();rr[u]=req;aa=zero.copy();aa[u]=sel;cc=np.zeros(len(ix),'f4');cc[u]=conf;out[nm]=rr;out[nm+'_act']=aa;out[nm+'_cf']=cc;rows+=report(q,g,ff,ss,br[ix],rr,aa,cc,stats,nm)
 # Independent scalar check of observed features and contract fills for deterministic small sample.
 checks=0
 for i in np.random.default_rng(8800+m+stage).choice(len(u),min(12,len(u)),False):
  j=int(z['j'][i]);a=int(z['f'][i]);sub=scan(q[:j+1],tuple(x[:j+1] for x in pre),z['f'][i:i+1],z['s'][i:i+1],z['j'][i:i+1]);np.testing.assert_allclose(sub['x'][0],z['x'][i],rtol=1e-5,atol=1e-6);checks+=F
  for ac in range(A):
   v,k,e,age,cv=fill(q,g,z['f'][i:i+1],z['s'][i:i+1],z['req'][i:i+1,ac]);np.testing.assert_array_equal(k[0],z['k'][i,ac]);np.testing.assert_array_equal(v[0,k[0]],z['val'][i,ac,k[0]]);checks+=3
 tag=f'{m}_{ci}_{stage}';np.savez_compressed(D/f'req_{tag}.npz',**out);pd.DataFrame(rows).assign(month=m,ci=ci,stage=stage,anchors=len(u)).to_csv(D/f'score_{tag}.csv',index=False);(D/f'qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),anchors=len(u),checks=checks,sha=R.sha(D/f'req_{tag}.npz'))));print('EVAL',tag,len(ix),len(u),flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);train(m) if sys.argv[2]=='fit' else evaluate(m,int(sys.argv[2]),int(sys.argv[3]))
