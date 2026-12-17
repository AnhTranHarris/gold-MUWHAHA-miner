import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import pathlib,sys,ctypes as C,json,hashlib
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent; B=D.parent;sys.path.insert(0,str(B/'H06R'));import research as h
F,S,A=40,64,19;NA=-1000000000;INF=2147483647; P=C.c_void_p
lib=C.CDLL(str(D/'grid.so'));lib.make.argtypes=[P,C.c_int];lib.make.restype=P;lib.destroy.argtypes=[P];lib.scan.argtypes=[P,P,P,P,C.c_int,P,P,P,P,P,C.c_int]
CONFIGS=h.CONFIGS+[h.STRESS];W=h.W/'ap eeg'.replace(' ','');W.mkdir(exist_ok=True)
def scan(e,f,s,r):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');r=np.ascontiguousarray(r,'i4');n=len(f);x=np.zeros((n,S,F),'f4');o=np.full((n,S),-1,'i4');g=np.full((n,S),-1,'i1');v=np.full((n,S,A),NA,'i4');rr=np.full((n,S,A),-1,'i4');lib.scan(e,f.ctypes.data,s.ctypes.data,r.ctypes.data,n,x.ctypes.data,o.ctypes.data,g.ctypes.data,v.ctypes.data,rr.ctypes.data,1);return x,o,g,v,rr

def basis(x,mode):
 if mode=='uniform':z=x[:,:12]
 elif mode=='fib':z=x[:,np.r_[0:16,16,22,28,34]]
 else:z=x
 z=np.asarray(z,'f4');return np.concatenate([z,z[:,1:]*z[:,1:],z[:,2:3]*z[:,1:],z[:,5:6]*z[:,1:]],axis=1)

def fit(data,mask,mode):
 x,o,g,v,rr=data;act=np.r_[0,1:10] if mode in ('uniform','equalfull') else np.r_[0,10:19]; models=[]
 for k in range(6):
  ii,jj=np.where(mask[:,None]&(g==k)&(o>0));ii,jj=ii[::2],jj[::2];z=basis(x[ii,jj],mode);yy=v[ii,jj];ref=REFV[ii];refok=REFK[ii];dim=z.shape[1];co=np.zeros((dim,1+3*9),'f4');co[0,:]=-10000; counts=[]
  # early exit advantage vs executable reference, fitted only on known labels
  good=(yy[:,0]!=NA)&refok
  def ridge(a,b):
   if len(a)<100:return None
   mat=a.T@a;mat.flat[::len(mat)+1]+=max(10,len(a)*.003);return np.linalg.solve(mat,a.T@b)
  c=ridge(z[good],np.clip(yy[good,0]-ref[good],-2000,2000).astype('f4'))
  if c is not None:co[:,0]=c
  for j,a in enumerate(act[1:]):
   good=(yy[:,a]!=NA)&(yy[:,0]!=NA);dif=yy[good,a]-yy[good,0];y=np.column_stack([np.clip(dif,-2000,2000),yy[good,a]>0,np.maximum(0,-dif)]).astype('f4');y[:,2]=np.minimum(y[:,2],2000);c=ridge(z[good],y)
   if c is not None:co[:,1+3*j:4+3*j]=c
   counts.append(int(good.sum()))
  models.append(co)
 return np.stack(models)

def pred(data,model,mode):
 x,o,g,v,rr=data;out=np.full((*o.shape,28),-10000,'f4')
 for k in range(6):
  ii,jj=np.where(g==k)
  for start in range(0,len(ii),50000):
   a,b=ii[start:start+50000],jj[start:start+50000];out[a,b]=basis(x[a,b],mode)@model[k]
 return out

def memfit(data,mask,rv,rk):
 x,o,g,v,_=data;# group/age bins, actual reference outcomes and positive-only superior corrective outcomes
 tab=np.zeros((6,6,6),'f8')
 for k in range(6):
  for t in range(6):
   i,j=np.where(mask[:,None]&(g==k)&(np.minimum(5,(x[:,:,1]*6).astype('i4'))==t)&(v[:,:,0]!=NA)&rk[:,None]);actual=rv[i];now=v[i,j,0];best=np.max(v[i,j],axis=1);good=(best>0)&(best>actual);tab[k,t]=[len(i),actual.sum(),(actual>0).sum(),good.sum(),(best[good]-actual[good]).sum(),(now-actual).sum()]
 return tab

def requests(r,data,p,mode,threshold,role,mem=None):
 x,o,g,v,rr=data;state=g%3;eligible=(o>0);act=np.arange(1,10) if mode in ('uniform','equalfull') else np.arange(10,19);adv=p[:,:,1::3].copy();prob=np.clip(p[:,:,2::3],0,1);down=np.maximum(p[:,:,3::3],0);age=x[:,:,1]*30000
 # hard time contract is based only on observed age, never label coverage
 for j,a in enumerate(act):adv[:,:,j]=np.where(age+[1000,3000,5000][(a-1)%9//3]<=29000,adv[:,:,j]-.10*down[:,:,j],-1e9)
 best=adv.argmax(2);value=np.take_along_axis(adv,best[:,:,None],2)[:,:,0];bp=np.take_along_axis(prob,best[:,:,None],2)[:,:,0]
 early=p[:,:,0].copy();
 if mem is not None:
  # Frozen, matured reference-history prior; corrective memory supplies evidence only, not live outcome.
  k=np.maximum(0,g);t=np.minimum(5,(x[:,:,1]*6).astype('i4'));m=mem[k,t];n=m[:,:,0];actual=m[:,:,5]/np.maximum(1,n);corr=m[:,:,3]/np.maximum(1,n);early=.8*early+.2*actual;value=value+10*(corr-.5)
 # independent harvesting and recovery/survival authorities, earliest observation only
 before=(r[:,None]<=0)|(o<r[:,None]);harvest=eligible&before&(state==2)&(early>threshold)&(value<threshold)
 survive=eligible&before&(state!=2)&(early>threshold+20)&(value<0)
 flag=harvest if role=='harvest' else survive if role=='survive' else harvest|survive if role=='joint' else np.zeros_like(harvest)
 earlyreq=np.where(flag,o,INF).min(1);out=np.where(earlyreq<INF,earlyreq,r).astype('i4')
 if role in ('runner','recover','joint'):
  at=eligible&(o==r[:,None])&(earlyreq[:,None]==INF)&(value>threshold)&(bp>.5)
  if role=='runner':at&=state==2
  elif role=='recover':at&=state!=2
  ii,jj=np.where(at);a=act[best[ii,jj]];out[ii]=rr[ii,jj,a] # pre-simulated causal target/failure/horizon contract; missing remains unresolved
 return out

def score(q,gap,f,s,r,req,lat):
 v,k,e=h.grade(q,gap,f,s,req,lat);bv,bk,be=h.grade(q,gap,f,s,r,lat);c=k&bk;return dict(n=len(f),known=int(k.sum()),wins=int((k&(v>0)).sum()),net_cents=int(v[k].sum()),common=int(c.sum()),delta_cents=int((v[c]-bv[c]).sum()),lost_known=int((bk&~k).sum()),new_known=int((~bk&k).sum()),loss5=int((k&(v<=-500)).sum()),changed=int((req!=r).sum()),hold_ms=int((q['t'][e[k]]-q['t'][f[k]]).sum()))

def sample(m,q,e,f,s,r):
 idx=np.sort(np.random.default_rng(8300+m).choice(len(f),min(5500,len(f)),False));f,s,r=f[idx],s[idx],r[idx];data=scan(e,f,s,r);np.savez_compressed(W/f'sample{m}.npz',f=f,s=s,r=r,**dict(zip(['x','o','g','v','rr'],data)));return data,f,s,r

def train(m):
 global REFV,REFK
 q=h.raw(m-1);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];a=np.load(W/f'sample{m-1}.npz');data=tuple(a[k] for k in ['x','o','g','v','rr']);f,s,r=[a[k] for k in ['f','s','r']];days=q['t'][f]//86400000;ud=np.unique(days);split=ud[int(len(ud)*.65)]*86400000;mask=q['t'][f]+30000<split;cal=q['t'][f]>=split;REFV,REFK,_=h.grade(q,gap,f,s,r);mem=memfit(data,mask,REFV,REFK);models={};gates={};records=[]
 for mode in ['uniform','fib','equalfull','joint']:
  models[mode]=fit(data,mask,mode);p=pred(data,models[mode],mode)
  for role in ['harvest','survive','runner','recover','joint']:
   for usemem in ([False,True] if mode=='joint' else [False]):
    name=f'{mode}_{role}'+('_memory' if usemem else '');best=0;gates[name]=1e9
    for t in [0,10,25,50,100]:
     req=requests(r,data,p,mode,t,role,mem if usemem else None);scores=[score(q,gap,f[cal],s[cal],r[cal],req[cal],lat) for lat in [0,250]];delta=min(z['delta_cents'] for z in scores);lost=max(z['lost_known'] for z in scores);n=int((req[cal]!=r[cal]).sum());records.append(dict(month=m,policy=name,threshold=t,delta_nominal=scores[0]['delta_cents'],delta_stress=scores[1]['delta_cents'],lost_known=lost,changed=n));
     if lost==0 and n>=30 and delta>best:
      daily=[]
      for day in np.unique(days[cal]):
       z=cal&(days==day);daily.append(min(score(q,gap,f[z],s[z],r[z],req[z],lat)['delta_cents'] for lat in [0,250]))
      lcb=np.mean(daily)-np.std(daily,ddof=1)/np.sqrt(len(daily)) if len(daily)>1 else -1e9
      if lcb>0:best=delta;gates[name]=t
 return models,mem,gates,records

def main(m,configs):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];e=lib.make(q.ctypes.data,len(q));models,mem,gates,records=train(m) if m>1 else ({},None,{},[]);rows=[];qa=[];saved={};atlas=[];probrows=[];full=[]
 f,s=h.source(m,q);idx=np.sort(np.random.default_rng(900+m).choice(len(f),min(2500,len(f)),False));d=scan(e,f[idx],s[idx],np.full(len(idx),-1,'i4'));v=d[3];ok=v[:,:,0]!=NA
 for a in range(1,A):
  mask=ok&(v[:,:,a]!=NA);atlas.append(dict(month=m,population='source sampled',action=a,n=int(mask.sum()),positive=int((mask&(v[:,:,a]>0)).sum()),better=int((mask&(v[:,:,a]>v[:,:,0])).sum()),delta_cents=int((v[:,:,a][mask]-v[:,:,0][mask]).sum())))
 del d,v
 for ci,c in enumerate(configs):
  a=h.load_entries(m,c);f=a['fill_ordinal'];s=a['side'];assert np.array_equal(q['t'][f],a['fill_ms']) and np.array_equal(q['a'][f],a['fill_ask_cents']) and np.array_equal(q['b'][f],a['fill_bid_cents']);
  with np.load(B/'H06R2'/f'decisions_{m}.npz') as z:r=z[c+'_reference'].astype('i4')
  for lat in [0,250]:full.append(dict(month=m,config=c,latency=lat,**score(q,gap,f,s,r,r,lat)))
  nfull=len(f);idx=np.sort(np.random.default_rng(8300+m if ci==0 else 7300+100*ci+m).choice(len(f),min(5500 if ci==0 else 2500,len(f)),False));f,s,r=f[idx],s[idx],r[idx];d=scan(e,f,s,r);x,o,g,v,rr=d
  if ci==0:np.savez_compressed(W/f'sample{m}.npz',f=f,s=s,r=r,**dict(zip(['x','o','g','v','rr'],d)))
  reqs={'reference':r.copy()};nchecks=0;nprefix=0;ac=np.zeros((A,4),'i8')
  for j in range(0,len(o),max(1,len(o)//100)):
   for k in range(0,S,7):
    for a in [0,1,5,10,15,18]:
     if rr[j,k,a]<=0:continue
     u=f[j];ix=u+rr[j,k,a]+1;assert ix<len(q) and q['t'][ix]-q['t'][u]<=30000 and gap[ix]==gap[u];cash=q['b'][u]-q['a'][ix]-2 if s[j] else q['b'][ix]-q['a'][u]-2;assert cash==v[j,k,a];nchecks+=1
  for a in range(1,A):
   ok=(v[:,:,a]!=NA)&(v[:,:,0]!=NA);ac[a]+=[ok.sum(),(ok&(v[:,:,a]>0)).sum(),(ok&(v[:,:,a]>v[:,:,0])).sum(),(v[:,:,a][ok]-v[:,:,0][ok]).sum()]
  if m>1:
   for mode,model in models.items():
    p=pred(d,model,mode);act=np.arange(1,10) if mode in ('uniform','equalfull') else np.arange(10,19)
    for j,a in enumerate(act):
     mask=(v[:,:,a]!=NA)&(v[:,:,0]!=NA)&(g>=0);actual=v[:,:,a][mask]>0;pp=np.clip(p[:,:,2+3*j][mask],0,1);delta=v[:,:,a][mask]-v[:,:,0][mask];pr=p[:,:,1+3*j][mask];probrows.append(dict(month=m,config=c,mode=mode,action=int(a),n=int(mask.sum()),brier_sum=float(np.square(pp-actual).sum()),abs_delta_error_sum=float(np.abs(pr-delta).sum()),actual_positive=int(actual.sum())))
    for name,t in gates.items():
     if not name.startswith(mode+'_'):continue
     role=name[len(mode)+1:].replace('_memory','');mm=mem if name.endswith('_memory') else None
     reqs[name]=requests(r,d,p,mode,t,role,mm) if t<1e8 else r.copy()
     # predeclared ungated shadow policy (25 cents); not a proposed authorized policy
     reqs['shadow_'+name]=requests(r,d,p,mode,25,role,mm)
    del p
  ix=np.arange(0,len(f),max(1,len(f)//100))[:100];cut=int(np.median(f[ix]))+30;ix=ix[f[ix]<cut];ep=lib.make(q[:cut].ctypes.data,cut);d0=scan(ep,f[ix],s[ix],r[ix]);lib.destroy(ep);mask=d0[1]>0;assert np.array_equal(d0[1][mask],o[ix][mask]);np.testing.assert_array_equal(d0[0][mask],x[ix][mask]);nprefix=int(mask.sum())*F
  for a in range(1,A):atlas.append(dict(month=m,population=c,action=a,n=ac[a,0],positive=ac[a,1],better=ac[a,2],delta_cents=ac[a,3]))
  for name,req in reqs.items():
   for lat in [0,250]:rows.append(dict(month=m,config=c,policy=name,latency=lat,population_n=nfull,**score(q,gap,f,s,r,req,lat)))
   saved[c+'_'+name]=req
  saved[c+'_sample_index']=idx
  qa.append(dict(month=m,config=c,cash_checks=nchecks,prefix_checks=nprefix));print(m,c,len(f),nfull,flush=True)
  del d,x,o,g,v,rr,d0
 lib.destroy(e)
 files=[]
 for name,ls in [('score',rows),('cal',records),('atlas',atlas),('qa',qa),('prob',probrows),('reference_full',full)]:
  p=D/f'{name}_{m}.csv';pd.DataFrame(ls).to_csv(p,index=False);files.append(p)
 p=D/f'decisions_{m}.npz';np.savez_compressed(p,**saved);files.append(p);p=D/f'models_{m}.npz';np.savez_compressed(p,**models,**({'memory':mem} if mem is not None else {}));files.append(p);p=D/f'gates_{m}.json';p.write_text(json.dumps(gates,indent=2));files.append(p);(D/f'complete_{m}.json').write_text(json.dumps({'month':m,'configs':configs,'files':{p.name:h.sha(p) for p in files}},indent=2))
if __name__=='__main__':main(int(sys.argv[1]),CONFIGS)
