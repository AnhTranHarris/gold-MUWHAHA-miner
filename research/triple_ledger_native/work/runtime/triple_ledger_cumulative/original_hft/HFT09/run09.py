import os,sys,pathlib,ctypes as C,json,heapq,collections,hashlib
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'HFT08'));import run08 as U,guard08 as G
R,V,B,A7=U.R,U.V,U.B,U.A7
L=C.CDLL(str(D/'peak.so'));Q=C.c_void_p;I=C.c_int;L.peak.argtypes=[Q,I,Q,Q,Q,Q,I]+[Q]*6;A=13;Y=18;LAT=[0,250,1000];TARGET=np.array([0]*5+[300,300,500,500,700,700,1000,1000]);WINDOWS=[7000,14000,45000,180000];WEIGHTS=[.4,.3,.2,.1]
def scan(q,pre,f,s,j,stop=None):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');j=np.ascontiguousarray(j,'i4');st=None if stop is None else np.ascontiguousarray(stop,'i4');z=U.scan(q,pre,f,s,j,st);n=len(f);y=np.zeros((n,Y),'f4');r=np.zeros((n,A),'i4');v=np.zeros((n,A,3),'i4');k=np.zeros_like(v,'u1');mat=np.full(n,-1,'i4');known=np.zeros(n,'u1');L.peak(U.ptr(q),len(q),U.ptr(f),U.ptr(s),U.ptr(j),U.ptr(st) if st is not None else None,n,*map(U.ptr,(y,r,v,k,mat,known)));z.update(y=y,ar=r,av=v,ak=k,mat=mat,known=known.astype(bool));return z

def base(z):return U.base(z)
def ridge(X,y,w=None):
 if w is not None:
  s=np.sqrt(w).astype('f4');X=X*s[:,None];y=y*s[:,None]
 if len(X)<10:return np.zeros((X.shape[1],y.shape[1]),'f4')
 return V.ridge(X,y)
def teach(q,z,end):
 X=base(z);v=np.where(z['s']==0,q['b'][end]-q['a'][z['f']]-2,q['b'][z['f']]-q['a'][end]-2)/100.;dt=(q['t'][end]-q['t'][z['j']])/1000.;u=(v>0)&(dt>0)&z['known'];y=np.column_stack([np.clip(v,0,20),dt/30,(v>=3),(v>=5),(v>=7),(v>=5)&(dt<=5),(v>=5)&(dt<=10),np.clip(z['y'][:,0],-20,20),(z['y'][:,0]>=5),(z['y'][:,0]>=7)]).astype('f4');return np.array([ridge(X[u&(z['s']==s)],y[u&(z['s']==s)]) for s in [0,1]]),int(u.sum())
def features(z,tc,kind):
 X=base(z);p=np.einsum('nf,nfk->nk',X,tc[z['s']]);p[:,[0,7]]=np.clip(p[:,[0,7]],-20,20)/10;p[:,[1,2,3,4,5,6,8,9]]=np.clip(p[:,[1,2,3,4,5,6,8,9]],0,1);return np.column_stack([X,p]).astype('f4') if kind else X

def labels(z):
 v=z['av']/100.;k=z['ak'].all(2);worst=v.min(2);mean=v.mean(2);y=np.stack([np.clip(worst,-20,20),np.clip(mean,-20,20),(worst>=5),(worst>=7),np.minimum(0,worst-worst[:,0:1]),k],2).astype('f4');return y,k

def fit(z,tc,kind,rare=False):
 X=features(z,tc,kind);yy,k=labels(z);p=[];ac=[];n=[]
 for s in [0,1]:
  u=(z['s']==s)&z['known'];y=z['y'].copy();y[:,0:7]=np.clip(y[:,0:7],-20,30);p.append(ridge(X[u],y[u]));c=[]
  for a in range(A):
   w=(z['s']==s)&k[:,a];co=ridge(X[w],yy[w,a]);co[:,5]=ridge(X[z['s']==s],yy[z['s']==s,a,5:6])[:,0];c.append(co)
  ac.append(c);n.append(int(u.sum()))
 # rare tail specialist: same-side fitted conditional tail cash/magnitude, not oversampled probability denominator
 tail=[]
 for s in [0,1]:
  u=(z['s']==s)&z['known']&(z['y'][:,0]>=5);tail.append(ridge(X[u],np.column_stack([np.clip(z['y'][u,0],5,25),z['y'][u,1],z['y'][u,16]]).astype('f4')))
 return np.array(p),np.array(ac),np.array(tail),n

def predict(z,tc,co,ac,tail,kind):
 X=features(z,tc,kind);p=np.einsum('nf,nfy->ny',X,co[z['s']]);a=np.zeros((len(X),A,6),'f4');t=np.einsum('nf,nfy->ny',X,tail[z['s']]);
 for s in [0,1]:
  u=z['s']==s;a[u]=np.einsum('nf,afh->nah',X[u],ac[s])
 p[:,7:16]=np.clip(p[:,7:16],0,1);p[:,7:12]=np.minimum.accumulate(p[:,7:12],axis=1);p[:,12:15]=np.maximum.accumulate(p[:,12:15],axis=1);p[:,12:15]=np.minimum(p[:,12:15],p[:,9:10]);p[:,17]=np.clip(p[:,17],0,1);a[:,:,[2,3,5]]=np.clip(a[:,:,[2,3,5]],0,1);return p,a,t

def events(q,pre,f,s,base,source=False):
 an=U.anchors(q,f,s,base if source else None);i,h=np.where(an>=0);j=an[i,h];rt=np.where(base>=0,q['t'][np.maximum(base,0)],q['t'][f]-base-1);u=q['t'][j]<rt[i];i=i[u];j=j[u];return scan(q,pre,f[i],s[i],j,base[i] if source else None),i

def proposals(q,pre,f,s,parent,strict):
 u,z=G.elig(q,pre,f,s,parent,strict);del z;return scan(q,pre,f[u],s[u],parent[u]),u

def score(q,g,f,s,strict,parent,req,sel,name,stats=None):
 zero=np.zeros(6,'i8') if stats is None else stats;out=U.report(q,g,f,s,strict,req,sel,sel,zero,name);pa=U.report(q,g,f,s,parent,req,sel,sel,zero,name)
 for a,b in zip(out,pa):a.update(parent_delta=b['delta'],parent_lost5=b['lost500'],parent_gain5=b['gain500'],parent_lost7=b['lost700'],parent_gain7=b['gain700'])
 return out

def choose(z,p,a,t,th,pr,mode,mem=None):
 mark=z['x'][:,0];# forecast cash conditional on executable contract, compare against immediate.
 delta=a[:,:,0]-a[:,0:1,0];tailgain=a[:,:,2]-a[:,0:1,2];sc=delta+.5*tailgain+.12*a[:,:,4]
 if mode==2:sc+=.20*p[:,9:10]*np.maximum(0,t[:,0:1]-5)*(TARGET[None,:]>=500)
 if mem is not None:sc+=mem
 valid=(np.arange(A)[None,:]>0)&(a[:,:,5]>=.94)&(mark[:,None]>=1)&(mark[:,None]<5)&((TARGET[None,:]==0)|(TARGET[None,:]>mark[:,None]*100+10))&(p[:,9:10]>=pr)&(sc>=th)
 if mode==1:valid&=(TARGET[None,:]>=500)
 ch=np.argmax(np.where(valid,sc,-1e10),axis=1);ch[~valid.any(1)]=0;return ch

def replay(q,g,f,s,parent,z,ii,p,a,t,th,pr,mode,mem=0):
 out=parent.copy();sel=np.zeros(len(f),'i2');stats=np.zeros(6,'i8');done=set();books=[collections.deque() for _ in range(2)];cor=[collections.deque() for _ in range(2)];pending=[];seq=0
 # One causal decision per eligible anchor; a rejected proposal can be reconsidered at the next observed tier.
 for h in np.argsort(z['j'],kind='stable'):
  i=int(ii[h]);j=int(z['j'][h]);now=int(q['t'][j]);side=int(s[i]);mark=float(z['x'][h,0]);age=float(z['x'][h,1]);
  if i in done:continue
  adj=None
  if mem:
   while pending and pending[0][0]<j:
    mt,_,kind,ss,record=heapq.heappop(pending);(cor if kind else books)[ss].append((int(q['t'][mt]),record));stats[kind]+=1
   for book in [books[side],cor[side]]:
    while book and now-book[0][0]>180000:book.popleft()
   adj=np.zeros((1,A),'f4')
   for wi,w in enumerate(WINDOWS):
    sw=np.zeros(A);sv=np.zeros(A)
    for ts,(ac,m,ag,res) in reversed(books[side]):
     if now-ts>w:break
     wt=np.exp(-abs(m-mark)/1.5-abs(ag-age)/8);sw[ac]+=wt;sv[ac]+=wt*res
    adj[0]+=WEIGHTS[wi]*sv/(sw+6);stats[2]+=int((sw>0).sum())
    if mem==2:
     sw=np.zeros(A);sv=np.zeros(A)
     for ts,(ac,m,ag,gain) in reversed(cor[side]):
      if now-ts>w:break
      wt=np.exp(-abs(m-mark)/1.5-abs(ag-age)/8);sw[ac]+=wt;sv[ac]+=wt*gain
     adj[0]+=.25*WEIGHTS[wi]*sv/(sw+6);stats[3]+=int((sw>0).sum())
  ac=int(choose({ 'x':z['x'][h:h+1]},p[h:h+1],a[h:h+1],t[h:h+1],th,pr,mode,adj)[0]);
  if ac:out[i]=z['ar'][h,ac];sel[i]=ac;done.add(i)
  # Memory for accepted action or observed fallback. A fallback is never mislabeled as an immediate action.
  if mem and ac:
   v,k,e,*_=U.fill(q,g,f[i:i+1],s[i:i+1],out[i:i+1]);
   if k.all():
    seq+=1;heapq.heappush(pending,(int(e.max()),seq,0,side,(ac,mark,age,float(np.clip(v.min()/100-a[h,ac,0],-5,5)))))
   if mem==2 and z['known'][h] and k.all():
    vals=z['av'][h].min(1);valid=z['ak'][h].all(1)&(vals>max(0,v.min()))&(TARGET>=500);b=int(np.argmax(np.where(valid,vals,-1e9)))
    if valid.any():seq+=1;heapq.heappush(pending,(int(z['mat'][h]),seq,1,side,(b,mark,age,float(min(5,(vals[b]-v.min())/100)))))
 return out,sel,stats

def fitmonth(m):
 q=R.raw(m-1);g=V.gap(q);pre=A7.prefix(q);f,s,r=V.read(m-1,R.CF[0],q,g);strict=U.baseline(q,f,r);days=np.unique(q['t'][f]//86400000);a,b,c=[days[int(len(days)*x)]*86400000 for x in [.30,.70,.82]];rng=np.random.default_rng(9090+m)
 sf,ss,sr=V.read(m-1,'source',q,g);pool=np.flatnonzero(q['t'][sf]<a-32000);ix=np.sort(rng.choice(pool,min(5000,len(pool)),False));end=sf[ix]+sr[ix]+1;z,i=events(q,pre,sf[ix],ss[ix],end,True);tc,nt=teach(q,z,end[i]);del z
 pool=np.flatnonzero((q['t'][f]>=a)&(q['t'][f]<b-32000));ix=np.sort(rng.choice(pool,min(18000,len(pool)),False));z,i=events(q,pre,f[ix],s[ix],strict[ix]);ff,ss,jj=z['f'],z['s'],z['j'];del z;np0=0
 for st in [2,3]:
  d=U.prior(q,m-1,0,f,s,r,st)
  if d is not None:
   ix,pa,_=d;zz,u=proposals(q,pre,f[ix],s[ix],pa,strict[ix]);ti=q['t'][zz['f']];w=(ti>=a)&(ti<b-32000);ff=np.r_[ff,zz['f'][w]];ss=np.r_[ss,zz['s'][w]];jj=np.r_[jj,zz['j'][w]];np0+=int(w.sum());del zz
 z=scan(q,pre,ff,ss,jj);co0,ac0,t0,n0=fit(z,tc,0);co1,ac1,t1,n1=fit(z,tc,1);del z
 # prior-month calibration on complete chronological blocks, strict fallback as teacher of action economics; actual parent request support separately reported.
 ix=B.pick(q,f,np.flatnonzero(q['t'][f]>=c),6000,9091+m);z,i=events(q,pre,f[ix],s[ix],strict[ix]);p,ac,t=predict(z,tc,co1,ac1,t1,1);rows=[];gate=[1e6,1.1];best=0
 for th,pr in [(0,.1),(.15,.15),(.30,.2),(.50,.3),(1.,.4)]:
  rr,sel,stats=replay(q,g,f[ix],s[ix],strict[ix],z,i,p,ac,t,th,pr,2);sc=score(q,g,f[ix],s[ix],strict[ix],strict[ix],rr,sel,'cal');worst=min(x['delta'] for x in sc);rows.append(dict(th=th,pr=pr,worst=worst,**sc[0]));
  if worst>best and all(x['lost']==0 and x['gain500']>=x['lost500'] for x in sc):best=worst;gate=[th,pr]
 np.savez_compressed(D/f'model_{m}.npz',tc=tc,co0=co0,ac0=ac0,t0=t0,co1=co1,ac1=ac1,t1=t1,gate=gate);pd.DataFrame(rows).to_csv(D/f'cal_{m}.csv',index=False);(D/f'fit_{m}.json').write_text(json.dumps(dict(source=nt,actual=n1,actual_parent=np0,cal=len(ix),gate=gate)));print('FIT',m,nt,n1,np0,gate,flush=True)

def evalmonth(m,stage,ci=0):
 q=R.raw(m);g=V.gap(q);pre=A7.prefix(q);f,s,r=V.read(m,R.CF[ci],q,g);strict=U.baseline(q,f,r);data=U.prior(q,m,ci,f,s,r,stage)
 if data is None:
  pp=D.parent/'HFT08'/f'guard_req_{m}_{ci}_{stage}.npz'
  if not pp.exists():raise RuntimeError('no saved parent for this batch')
  with np.load(pp) as z:ix,parent,old=z['ix'],z['parent'],z['HFT06']
 else:ix,parent,old=data
 mod=np.load(D/f'model_{m}.npz');ff,ss,bb=f[ix],s[ix],strict[ix];zero=np.zeros(len(ix),'i2');out=dict(ix=ix,parent=parent,strict=bb,HFT06=old);rows=[];fore=[];checks=0
 for nm,rr in [('strict',bb),('HFT06',old),('HFT07',parent)]:rows+=score(q,g,ff,ss,bb,parent,rr,zero,nm)
 for anchor in ['proposal','tier']:
  z,ii=proposals(q,pre,ff,ss,parent,bb) if anchor=='proposal' else events(q,pre,ff,ss,parent);p0,a0,t0=predict(z,mod['tc'],mod['co0'],mod['ac0'],mod['t0'],0);p1,a1,t1=predict(z,mod['tc'],mod['co1'],mod['ac1'],mod['t1'],1)
  for nm,p in [('native',p0),('ledger',p1)]:
   u=z['known'];y=z['y'];fore.append(dict(anchor=anchor,model=nm,n=int(u.sum()),peak_mae=float(np.abs(p[u,0]-y[u,0]).sum()),time_mae=float(np.abs(p[u,1]-y[u,1]).sum()),tail_brier=float(((p[u,9]-y[u,9])**2).sum()),pred5=float(p[u,9].sum()),obs5=float(y[u,9].sum()),pred7=float(p[u,10].sum()),obs7=float(y[u,10].sum())))
  specs=[('native',p0,a0,t0,.15,.15,0,0),('ledger',p1,a1,t1,.15,.15,0,0),('tail',p1,a1,t1,.15,.15,2,0),('high_target',p1,a1,t1,.15,.15,1,0),('actual',p1,a1,t1,.15,.15,2,1),('dual',p1,a1,t1,.15,.15,2,2),('calibrated',p1,a1,t1,*mod['gate'],2,0)]
  for nm,p,a,t,th,pr,mode,mem in specs:
   rr,sel,stats=replay(q,g,ff,ss,parent,z,ii,p,a,t,float(th),float(pr),mode,mem);name=anchor+'_'+nm;out[name]=rr;out[name+'_act']=sel;rows+=score(q,g,ff,ss,bb,parent,rr,sel,name,stats)
  # Scalar independent robust-peak checks for known paths. Prefix equality of causal features.
  for h in np.random.default_rng(9980+m+stage).choice(len(ii),min(12,len(ii)),False):
   j=int(z['j'][h]);f0=int(z['f'][h]);s0=int(z['s'][h]);sub=U.scan(q[:j+1],tuple(x[:j+1] for x in pre),z['f'][h:h+1],z['s'][h:h+1],z['j'][h:h+1]);np.testing.assert_allclose(sub['x'][0],z['x'][h],rtol=1e-5,atol=1e-6);checks+=U.F
   if z['known'][h]:
    jj=np.arange(j,np.searchsorted(q['t'],q['t'][f0]+26500),dtype='i4');v,k,*_=U.fill(q,g,np.full(len(jj),f0,'i4'),np.full(len(jj),s0,'i1'),jj);good=k.all(1);assert good.any();best=v[good].min(1).max()/100;assert abs(best-z['y'][h,0])<1e-5;checks+=1
  del z,p0,p1,a0,a1
 tag=f'{m}_{ci}_{stage}';np.savez_compressed(D/f'req_{tag}.npz',**out);pd.DataFrame(rows).assign(month=m,ci=ci,stage=stage).to_csv(D/f'score_{tag}.csv',index=False);pd.DataFrame(fore).assign(month=m,ci=ci,stage=stage).to_csv(D/f'forecast_{tag}.csv',index=False);(D/f'qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),checks=checks,sha=R.sha(D/f'req_{tag}.npz'))));print('EVAL',tag,len(ix),checks,flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);fitmonth(m) if sys.argv[2]=='fit' else evalmonth(m,int(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else 0)
