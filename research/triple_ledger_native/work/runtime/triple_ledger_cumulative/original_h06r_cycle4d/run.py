import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,json,ctypes as C
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent;sys.path.insert(0,str(B/'H06R4'));import run as a
h=a.h;S,F=a.S,a.F;NA=a.NA;INF=a.INF;P=C.c_void_p;HS=np.array([0,250,1000,3000,5000,8000,12000]);LS=[0,1000];H=len(HS);L=len(LS);K=6;STRESSES=[0,250,500,1000];CONFIGS=a.CONFIGS;MODES=['tick','structural'];ROLES=['harvest','survive','runner','recover','cooperative']
lib=C.CDLL(str(D/'surface.so'));lib.labels.argtypes=[P,C.c_int,P,P,P,P,C.c_int,P,P,P];lib.mark.argtypes=[P,P,P,P,C.c_int,P]
W=h.W/'surface4d';W.mkdir(exist_ok=True)
def ptr(x):return x.ctypes.data
def gapof(q):return np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4')
def sample(m,c):
 z=h.load_entries(m,c);f=z['fill_ordinal'];s=z['side'];
 with np.load(B/'H06R4C'/f'decisions_{m}.npz') as zc:r=zc[c].astype('i4')
 with np.load(B/'H06R4'/f'decisions_{m}.npz') as zz:old=zz[c+'_sample_index']
 pool=np.setdiff1d(np.arange(len(f)),old,assume_unique=True);i=CONFIGS.index(c);idx=np.sort(np.random.default_rng(94000+m+100*i).choice(pool,min(len(pool),3000 if i==0 else 1000),False));return idx,f[idx],s[idx],r[idx]
def data(q,gap,e,f,s,r,labels=True):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');r=np.ascontiguousarray(r,'i4');n=len(f);x=np.zeros((n,S,F),'f4');o=np.full((n,S),-1,'i4');g=np.full((n,S),-1,'i1');dummy=np.zeros(1,'i4');a.lib.scan(e,ptr(f),ptr(s),ptr(r),n,ptr(x),ptr(o),ptr(g),ptr(dummy),ptr(dummy),0);mark=np.full(o.shape,NA,'i4');lib.mark(ptr(q),ptr(f),ptr(s),ptr(o),n,ptr(mark));
 if not labels:return x,o,g,mark,None,None,None
 y=np.full((*o.shape,H,L),NA,'i4');mn=y.copy();el=np.zeros(y.shape,'i1');lib.labels(ptr(q),len(q),ptr(gap),ptr(f),ptr(s),ptr(o),n,ptr(y),ptr(mn),ptr(el));return x,o,g,mark,y,mn,el
def basis(x,mode):
 z=x[:,:12] if mode=='tick' else x;i=z[:,1:12];terms=[z,i*i,i[:,1:2]*i[:,[0,4,5,6,7,8,9]]]
 if mode=='structural':terms += [z[:,16::6]*z[:,2:3],z[:,18::6]*z[:,5:6],z[:,20::6]*z[:,7:8],z[:,13:15]*z[:,2:3]]
 return np.concatenate(terms,axis=1).astype('f4')
def ridge(z,y):
 if len(z)<120:return None
 m=z.T@z;m.flat[::len(m)+1]+=max(10,len(z)*.002);return np.linalg.solve(m,z.T@y).astype('f4')
def fit(q,gap,f,s,r,d,fitmask,mode):
 x,o,g,mark,y,mn,el=d;dim=basis(x[0,:1],mode).shape[1];coef=np.zeros((6,dim,H,L,K),'f4');early=np.zeros((6,dim,L),'f4');early[:,0,:]=-1e4;counts=[]
 refs=[h.grade(q,gap,f,s,r,lat)[:2] for lat in LS]
 for k in range(6):
  i,j=np.where(fitmask[:,None]&(g==k)&(o>0));i,j=i[::2],j[::2];z=basis(x[i,j],mode);v=mark[i,j]
  for l,lat in enumerate(LS):
   bv,bk=refs[l];good=(y[i,j,0,l]!=NA)&bk[i];c=ridge(z[good],np.clip(y[i[good],j[good],0,l]+v[good]-bv[i[good]],-3000,3000).astype('f4'))
   if c is not None:early[k,:,l]=c
   for b in range(H):
    yy=y[i,j,b,l];valid=el[i,j,b,l]>0;good=valid&(yy!=NA);cg=ridge(z[valid],good[valid].astype('f4'))
    if cg is not None:coef[k,:,b,l,5]=cg
    tg=yy[good];target=np.column_stack([np.clip(tg,-3000,3000),tg<-25,tg>25,tg+v[good]>0,np.minimum(3000,np.maximum(0,-mn[i[good],j[good],b,l]))]).astype('f4');c=ridge(z[good],target)
    if c is not None:coef[k,:,b,l,:5]=c
    counts.append([k,b,lat,int(valid.sum()),int(good.sum())])
 return coef,early,counts
def predict(d,model,mode):
 x,o,g,mark,*_=d;coef,early=model;p=np.zeros((*o.shape,H,L,K),'f4');ep=np.full((*o.shape,L),-1e4,'f4')
 for k in range(6):
  i,j=np.where(g==k)
  for start in range(0,len(i),20000):
   aa,bb=i[start:start+20000],j[start:start+20000];z=basis(x[aa,bb],mode);p[aa,bb]=(z@coef[k].reshape(z.shape[1],-1)).reshape(-1,H,L,K);ep[aa,bb]=z@early[k]
 for k in [1,2,3,5]:p[...,k]=np.clip(p[...,k],0,1)
 p[...,4]=np.maximum(0,p[...,4]);return p,ep
def policy(q,f,r,d,p,ep,role,threshold,risk=.10):
 x,o,g,mark,*_=d;st=g%3;age=x[:,:,1]*30000.;eligible=o>0;value=p[...,0]-p[:,:,0:1,:,0]-risk*np.maximum(0,p[...,4]-p[:,:,0:1,:,4]);worst=value.min(axis=3);cover=p[...,5].min(axis=3);gain=p[...,2].min(axis=3);loss=p[...,1].max(axis=3);ok=(age[:,:,None]+HS[None,None,:]<=29000.1)&(cover>=.96);ok[:,:,0]=False;vv=np.where(ok,worst,-1e6);best=vv.argmax(2);v=vv.max(2);gb=np.take_along_axis(gain,best[:,:,None],2)[:,:,0];lb=np.take_along_axis(loss,best[:,:,None],2)[:,:,0];before=(r[:,None]<=0)|(o<r[:,None]);early=ep.min(2);imcover=p[:,:,0,:,5].min(2);har=eligible&before&(st==2)&(early>threshold)&(v<threshold)&(imcover>=.97);sur=eligible&before&(st!=2)&(early>threshold+25)&(v<0)&(imcover>=.97);mask=har if role=='harvest' else sur if role=='survive' else har|sur if role=='cooperative' else np.zeros_like(har);er=np.where(mask,o,INF).min(1);out=np.where(er<INF,er,r).astype('i4')
 if role in ('runner','recover','cooperative'):
  at=eligible&(o==r[:,None])&(er[:,None]==INF)&(v>threshold)&(gb>lb)&(gb>.22)&(age<28000)
  if role=='runner':at&=st==2
  if role=='recover':at&=st!=2
  ii,jj=np.where(at);target=q['t'][f[ii]+o[ii,jj]]+HS[best[ii,jj]];rr=np.searchsorted(q['t'],target)-f[ii];after=(o[ii]>r[ii,None])&(o[ii]<=rr[:,None]);stop=after&((v[ii]<=0)|(p[ii,:,0,:,5].min(2)<.96));first=np.where(stop,o[ii],INF).min(1);out[ii]=np.minimum(rr,first).astype('i4')
 return out
def metrics(q,gap,f,s,r,req,lat):
 z=a.score(q,gap,f,s,r,req,lat);bv,bk,be=h.grade(q,gap,f,s,r,lat);v,k,ex=h.grade(q,gap,f,s,req,lat);early=bk&k&(ex<be);z.update(ref_net_cents=int(bv[bk].sum()),ref_known=int(bk.sum()),ref_wins=int((bk&(bv>0)).sum()),early_win_to_loss=int((early&(bv>0)&(v<=0)).sum()),early_loss_to_win=int((early&(bv<=0)&(v>0)).sum()));return z
def get(m,c):
 q=h.raw(m);gap=gapof(q);idx,f,s,r=sample(m,c);e=a.lib.make(ptr(q),len(q));d=data(q,gap,e,f,s,r);a.lib.destroy(e);return q,gap,idx,f,s,r,d
def train(m):
 q,gap,idx,f,s,r,d=get(m-1,CONFIGS[0]);days=q['t'][f]//86400000;ud=np.unique(days);split=ud[int(.65*len(ud))]*86400000;fm=q['t'][f]+30000<split;cm=q['t'][f]>=split;models={};gates={};cal=[];counts=[]
 for mode in MODES:
  co,ep,ct=fit(q,gap,f,s,r,d,fm,mode);models[mode]=(co,ep);counts += [dict(month=m,mode=mode,group=k,horizon_ms=int(HS[b]),latency=lat,eligible=n,known=kn) for k,b,lat,n,kn in ct];p,e=predict(d,models[mode],mode)
  for role in ROLES:
   name=mode+'_'+role;gates[name]=1e9;best=0
   for t in [0,10,25,50,100]:
    rr=policy(q,f,r,d,p,e,role,t);zs=[a.score(q,gap,f[cm],s[cm],r[cm],rr[cm],lat) for lat in [0,250,1000]];delta=min(z['delta_cents'] for z in zs);lost=max(z['lost_known'] for z in zs);ch=int((rr[cm]!=r[cm]).sum());cal.append(dict(month=m,policy=name,threshold=t,delta_worst=delta,lost_known=lost,changed=ch))
    if ch>=30 and lost==0 and delta>best:
     dd=[]
     for day in np.unique(days[cm]):
      mask=cm&(days==day);dd.append(min(a.score(q,gap,f[mask],s[mask],r[mask],rr[mask],lat)['delta_cents'] for lat in [0,250,1000]))
     if len(dd)>1 and np.mean(dd)-np.std(dd,ddof=1)/np.sqrt(len(dd))>0:best=delta;gates[name]=t
  del p,e
 return models,gates,cal,counts
def forecast(m,c,d,p,mode):
 x,o,g,mark,y,mn,el=d;rows=[]
 for b in range(H):
  for l,lat in enumerate(LS):
   valid=el[:,:,b,l]>0;known=valid&(y[:,:,b,l]!=NA);pr=p[:,:,b,l];z=y[:,:,b,l];rows.append(dict(month=m,config=c,mode=mode,horizon_ms=int(HS[b]),latency=lat,eligible=int(valid.sum()),known=int(known.sum()),coverage_brier=float(np.square(pr[:,:,5][valid]-known[valid]).sum()),positive_brier=float(np.square(pr[:,:,3][known]-(z[known]+mark[known]>0)).sum()),gain_brier=float(np.square(pr[:,:,2][known]-(z[known]>25)).sum()),loss_brier=float(np.square(pr[:,:,1][known]-(z[known]<-25)).sum()),abs_error=float(np.abs(pr[:,:,0][known]-z[known]).sum())))
 return rows
def qa(q,gap,f,s,d):
 x,o,g,mark,y,mn,el=d;checks=0
 for i in range(0,len(f),max(1,len(f)//30)):
  u=f[i]
  for j in range(0,S,8):
   if o[i,j]<=0:continue
   k=u+o[i,j]
   for b,t in enumerate(HS):
    for l,lat in enumerate(LS):
     eligible=q['t'][k]+t<=q['t'][u]+29000;assert bool(el[i,j,b,l])==eligible
     if not eligible:continue
     rr=max(k,int(np.searchsorted(q['t'],q['t'][k]+t)))
     if rr>=len(q):known=False
     else:
      ee=max(rr+1,int(np.searchsorted(q['t'],q['t'][rr]+lat))) if lat else rr+1;known=ee<len(q) and q['t'][ee]<=q['t'][u]+30000 and gap[ee]==gap[u]
     assert known==(y[i,j,b,l]!=NA),(i,j,b,l,known)
     if known:
      val=(q['b'][u]-q['a'][ee]-2 if s[i] else q['b'][ee]-q['a'][u]-2);assert val-mark[i,j]==y[i,j,b,l];seq=(q['b'][u]-q['a'][k:ee+1]-2 if s[i] else q['b'][k:ee+1]-q['a'][u]-2);assert seq.min()-mark[i,j]==mn[i,j,b,l]
     checks+=1
 return checks
def main(m):
 models,gates,cal,counts=train(m) if m>1 else ({},{},[],[]);q=h.raw(m);gap=gapof(q);e=a.lib.make(ptr(q),len(q));rows=[];probs=[];atlas=[];saved={};qc=pc=0
 for c in CONFIGS+['source']:
  if c=='source':
   f,s=h.source(m,q);ix=np.sort(np.random.default_rng(95000+m).choice(len(f),min(1000,len(f)),False));f,s=f[ix],s[ix];r=np.full(len(f),-1,'i4')
  else:ix,f,s,r=sample(m,c)
  d=data(q,gap,e,f,s,r);x,o,g,mark,y,mn,el=d;qc+=qa(q,gap,f,s,d);ixq=np.arange(0,len(f),max(1,len(f)//40));cut=int(f[ixq[len(ixq)//2]])+40;ixq=ixq[f[ixq]<cut];et=a.lib.make(ptr(q[:cut]),cut);dt=data(q[:cut],gap[:cut],et,f[ixq],s[ixq],r[ixq],False);a.lib.destroy(et);ms=dt[1]>0;assert np.array_equal(dt[1][ms],o[ixq][ms]);np.testing.assert_array_equal(dt[0][ms],x[ixq][ms]);pc+=int(ms.sum())*F
  for st in range(3):
   for b,t in enumerate(HS):
    for l,lat in enumerate(LS):
     elig=(g>=0)&(g%3==st)&(el[:,:,b,l]>0);known=elig&(y[:,:,b,l]!=NA);v=y[:,:,b,l][known];mk=mark[known];atlas.append(dict(month=m,config=c,state=st,horizon_ms=int(t),latency=lat,eligible=int(elig.sum()),known=len(v),positive=int((v+mk>0).sum()),gain25=int((v>25).sum()),loss25=int((v<-25).sum()),delta_sum=int(v.sum())))
  if c=='source':continue
  reqs={'reference_4C':r}
  for mode,model in models.items():
   p,ep=predict(d,model,mode);probs+=forecast(m,c,d,p,mode)
   for role in ROLES:
    name=mode+'_'+role;t=gates[name];reqs[name]=policy(q,f,r,d,p,ep,role,t) if t<1e8 else r.copy();reqs['shadow_'+name]=policy(q,f,r,d,p,ep,role,25)
   del p,ep
  for name,rr in reqs.items():
   for lat in STRESSES:rows.append(dict(month=m,config=c,policy=name,latency=lat,**metrics(q,gap,f,s,r,rr,lat)))
   saved[c+'_'+name]=rr
  saved[c+'_sample_index']=ix;print(m,c,len(f),flush=True)
 a.lib.destroy(e);names=[]
 for key,rr in [('score',rows),('cal',cal),('fit',counts),('forecast',probs),('atlas',atlas)]:
  name=f'{key}_{m}.csv';pd.DataFrame(rr).to_csv(D/name,index=False);names.append(name)
 for name,obj in [(f'decisions_{m}.npz',saved),(f'models_{m}.npz',{k+'_'+j:v[i] for k,v in models.items() for i,j in enumerate(['surface','early'])})]:np.savez_compressed(D/name,**obj);names.append(name)
 name=f'gates_{m}.json';(D/name).write_text(json.dumps(gates,indent=2));names.append(name);(D/f'complete_{m}.json').write_text(json.dumps(dict(month=m,label_checks=qc,prefix_checks=pc,files={n:h.sha(D/n) for n in names}),indent=2));print('SEALED',m,qc,pc,{k:v for k,v in gates.items() if v<1e8},flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
