import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd,ctypes as C, pathlib,zipfile,io,sys,json,hashlib,time
D=pathlib.Path(__file__).resolve().parent;B=D.parent;W=pathlib.Path(os.getenv('H06_WORK','/tmp/h06_work'));RAW=pathlib.Path(os.getenv('H06_RAW','/tmp/h06_raw'));W.mkdir(exist_ok=True,parents=True)
FZ=W/'HybridGate_ENTRY_FREEZE_V21_20261128';sys.path.insert(0,str(FZ));from load_entries import load_entries,Q
S,F,Y=17,46,10;NA=-1000000000;INF=2147483647
CONFIGS=['R99 broad','R64 balanced','R61 broad'];STRESS='R120 volume broad';lib=C.CDLL(str(D/'engine.so'));P=C.c_void_p;I=C.c_int;lib.make.argtypes=[P,I];lib.make.restype=P;lib.destroy.argtypes=[P];lib.scan.argtypes=[P,P,P,P,I,P,P,P,P,P];ptr=lambda a:a.ctypes.data
AGES=[250,500,1000,2000,3000,5000,7000,9000,12000,15000,18000,21000,24000,26000,28000,29000,-1]
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def readzip(k,n):
 with zipfile.ZipFile(next(B.glob('HybridGate_'+k+'*.zip'))) as z:return np.load(io.BytesIO(z.read(n)),allow_pickle=False)
def raw(m):
 p=RAW/f'month{m:02}.bin';pins={pathlib.Path(n).name:h for h,n in [l.split() for l in (FZ/'audit/RAW_QUOTES.sha256').read_text().splitlines()]};assert sha(p)==pins[p.name];return np.memmap(p,dtype=Q,mode='r')
def source(m,q):
 p=next(B.glob('R9_JAN_COINEXX_HYPOTHETICAL*zip' if m==1 else 'R9_FEB_SEP_COINEXX*zip'))
 with zipfile.ZipFile(p) as z:
  n=next(x for x in z.namelist() if x.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'months/2026-{m:02}/' in x));a=pd.read_csv(z.open(n),usecols=['entry_quote_ordinal','entry_time_msc','entry_bid_usd','entry_ask_usd','side'])
 f=(a.entry_quote_ordinal.to_numpy()-1).astype('i4');s=(a.side=='SELL').to_numpy().astype('i1');assert np.array_equal(q['t'][f],a.entry_time_msc) and np.array_equal(q['b'][f],np.rint(a.entry_bid_usd*100)) and np.array_equal(q['a'][f],np.rint(a.entry_ask_usd*100));return f,s

def scan(e,f,s,r):
 f=np.ascontiguousarray(f,dtype='i4');s=np.ascontiguousarray(s,dtype='i1');r=np.ascontiguousarray(r,dtype='i2');n=len(f);x=np.zeros((n,S,F),'f4');o=np.full((n,S),-1,'i4');y=np.full((n,S,Y),NA,'i4');g=np.full((n,S),-1,'i1');strict=np.zeros(n,'i1');lib.scan(e,ptr(f),ptr(s),ptr(r),n,ptr(x),ptr(o),ptr(y),ptr(g),ptr(strict));return x,o,y,g,strict

def grade(q,gaps,f,s,r,lat=0):
 rr=f+r.astype('i4');safe=np.clip(rr,0,len(q)-1);e=rr+1
 if lat:e=np.maximum(e,np.searchsorted(q['t'],q['t'][safe]+lat))
 ee=np.clip(e,0,len(q)-1);known=(r>0)&(e<len(q))&(q['t'][ee]-q['t'][f]<=30000)&(gaps[ee]==gaps[f]);v=np.where(s==0,q['b'][ee]-q['a'][f]-2,q['b'][f]-q['a'][ee]-2);return np.where(known,v,0).astype('i8'),known,ee

def timer(q,f):
 r=np.searchsorted(q['t'],q['t'][f]+28000)-f;return np.where((r>0)&(r<32767),r,-1).astype('i2')

def atlas(m,c,q,f,s,data):
 x,o,y,g,strict=data;rows=[]
 for j in [2,5,9,12]:
  for h,label in [(3,5),(8,6)]:
   for side in [-1,0,1]:
    for st in [-1,0,1,2]:
     use=(y[:,j,label]>=0)&(strict==1)&((s==side) if side>=0 else True)&((g[:,j]%3==st) if st>=0 else True);z=y[use,j,label];ct=np.bincount(z,minlength=4);rows.append(dict(month=m,config=c,age_ms=AGES[j],horizon_s=h,side=side,state=st,n=len(z),none=ct[0],transient=ct[1],limited=ct[2],expanding=ct[3]))
 return rows

# Fixed nonlinear basis: normalized bounded features, signed-square and geometric interactions.
def basis(x,kind):
 a=x[:,np.r_[0:16,40:46] if kind=='tick' else np.arange(F)];a=np.clip(a,-8,8);b=np.tanh(a).astype('f4');u=b[:,[1,2,3,4,5,6,7,8,11,14,15]];extra=[u*u,u[:,1:2]*u[:,[0,3,4,5,6,7,8,9]],u[:,4:5]*u[:,[6,7,8,9]]]
 if kind!='tick':extra += [b[:,16:40:4]*b[:,2:3],b[:,17:40:4]*b[:,7:8],b[:,18:40:4]*b[:,5:6]]
 return np.concatenate([b,*extra],axis=1)
# heads: early cash delta, delay 1/3/5, 4 classes each for horizons 3/8, max/min remaining delta
NHEAD=14
def fit_sample(data,days,split,kind):
 x,o,y,g,st=data;co={};count=[]
 for k in range(6):
  ii,jj=np.where((g==k)&(o>0)&(days[:,None]<split)&(st[:,None]==1));ii=ii[::2];jj=jj[::2];xx=basis(x[ii,jj],kind);yy=y[ii,jj];C0=np.zeros((xx.shape[1],NHEAD),'f4');C0[0,4]=1;C0[0,8]=1
  for a,idx in [(0,1),(1,2),(2,3),(3,4),(4,5),(8,6),(12,7),(13,8)]:
   use=yy[:,idx]!=NA;n=int(use.sum());count.append((k,a,n));
   if n<100:continue
   z=xx[use];tar=yy[use,idx];target=np.eye(4,dtype='f4')[tar] if a in (4,8) else np.clip(tar,-1500,1500).astype('f4');M=z.T@z;M.flat[::len(M)+1]+=max(10,n*.002);c=np.linalg.solve(M,z.T@target);
   if a in (4,8):C0[:,a:a+4]=c
   if a not in (4,8):C0[:,a]=c
  co[k]=C0
 return co,count

def predict(data,co,kind):
 x,o,y,g,st=data;out=np.zeros((len(x),S,NHEAD),'f4');out[:,:,0:4]=-1e6;out[:,:,4]=1;out[:,:,8]=1
 for k in range(6):
  ii,jj=np.where((g==k)&(o>0))
  for start in range(0,len(ii),80000):
   a,b=ii[start:start+80000],jj[start:start+80000];out[a,b]=basis(x[a,b],kind)@co[k]
 for start in [4,8]:
  z=out[:,:,start:start+4];np.maximum(z,0,out=z);z/=np.maximum(z.sum(axis=2,keepdims=True),1e-8)
 return out

def req_early(r,data,p,mode,th,role):
 x,o,y,g,st=data;stt=g%3;v=p[:,:,0].copy();
 if mode=='joint_role':
  v-=35*p[:,:,11];v+=10*np.where(stt==2,p[:,:,9]+p[:,:,10],p[:,:,8]);v-=.04*np.maximum(-p[:,:,13],0)*(stt==2)
 mask=(o>0)&((r[:,None]<=0)|(o<r[:,None]))&(v>th)
 if role=='harvest':mask&=stt==2
 if role=='survive':mask&=stt!=2
 earliest=np.where(mask,o,INF).min(axis=1);return np.where(earliest==INF,r,earliest).astype('i4')

def req_runner(r,data,p,th,role,wide):
 x,o,y,g,st=data;stt=g%3;pr=p[:,:,8:12];delay=p[:,:,1:4].copy() if wide else p[:,:,1:3].copy();delay=np.where(x[:,:,1,None]*30000+np.array([1000,3000,5000][:delay.shape[2]])<=29000,delay,-1e6);val=np.max(delay,axis=2)-.10*np.maximum(-p[:,:,13],0);potential=pr[:,:,3]+(.5*pr[:,:,2] if role=='recover' else 0);failure=pr[:,:,0]+.5*pr[:,:,1];ok=(val>th)&(potential>failure)&(x[:,:,1]<28.9/30)
 if role=='expand':ok&=stt==2
 if role=='recover':ok&=stt!=2
 veto=(r>0)&(o[:,16]==r)&ok[:,16]
 # After veto, observe next milestone; never revert to the earlier shadow request.
 eligible=(o>r[:,None])&(o>0);stop=eligible&(~ok);earliest=np.where(stop,o,INF).min(axis=1);last=np.where(eligible,o,-1).max(axis=1);rr=np.where(earliest==INF,-1,earliest);return np.where(veto,rr,r).astype('i4')

def getreq(r,data,p,kind,th):
 if kind=='tick_early':return req_early(r,data,p,'plain',th,'all')
 if kind=='joint_early':return req_early(r,data,p,'plain',th,'all')
 if kind in ('harvest','survive'):return req_early(r,data,p,'joint_role',th,kind)
 if kind in ('expand','recover'):return req_runner(r,data,p,th,kind,True)
 raise ValueError(kind)
KINDS=['tick_early','joint_early','harvest','survive','expand','recover']
def calibrate(q,gaps,f,s,r,d,days,split,pred):
 base,bk,_=grade(q,gaps,f,s,r);ud=np.unique(days[days>=split]);valid=days>=split;rows=[];threshold={k:1e9 for k in KINDS}
 for name in KINDS:
  p=pred['tick' if name=='tick_early' else 'joint'];best=0
  for th in [0,5,10,20,40,80,160]:
   rr=getreq(r,d,p,name,th);v,k,_=grade(q,gaps,f,s,rr);changed=valid&(rr!=r);common=changed&k&bk;diff=v[common]-base[common];daily=np.array([diff[days[common]==i].sum() for i in ud]);lcb=float(daily.mean()-daily.std(ddof=1)/np.sqrt(len(daily))) if len(daily)>1 else -1e9;added=int((changed&bk&~k).sum());delta=int(diff.sum());rows.append((name,th,int(common.sum()),delta,added,lcb));
   if common.sum()>=30 and added==0 and lcb>0 and delta>best:best=delta;threshold[name]=th
 return threshold,rows

def collect(q,gaps,f,s,r,d,models,th,m,c):
 base,bk,_=grade(q,gaps,f,s,r);reqs={'reference':r.astype('i4')};rows=[];prob=[]
 if models:
  pt=predict(d,models['tick'],'tick');pj=predict(d,models['joint'],'joint');
  for name in KINDS:reqs[name]=getreq(r,d,pt if name=='tick_early' else pj,name,th[name])
  # Composition: earliest independently authorized stop, otherwise runner/recovery may veto observed reference.
  a=reqs['harvest'];b=reqs['survive'];early=np.minimum(np.where(a!=r,a,INF),np.where(b!=r,b,INF));run=np.where(reqs['expand']!=r,reqs['expand'],reqs['recover']);reqs['cooperative']=np.where(early!=INF,early,run).astype('i4')
  for name,p in [('tick',pt),('joint',pj)]:
   for h,l,ix in [(3,5,4),(8,6,8)]:
    mask=d[2][:,:,l]>=0;yt=d[2][:,:,l][mask];pr=p[:,:,ix:ix+4][mask];bs=((pr-np.eye(4,dtype='f4')[yt])**2).sum(axis=1);prob.append(dict(month=m,config=c,model=name,horizon=h,n=len(yt),brier_sum=float(bs.sum()),correct=int((pr.argmax(1)==yt).sum())))
 else:
  for name in KINDS+['cooperative']:reqs[name]=r.astype('i4').copy()
 for lat in [0,250]:
  bv,bb,_=grade(q,gaps,f,s,r,lat)
  for name,rr in reqs.items():
   v,k,e=grade(q,gaps,f,s,rr,lat)
   for side in [-1,0,1]:
    mask=np.ones(len(f),bool) if side<0 else s==side;z=mask&k;common=z&bb;rows.append(dict(month=m,config=c,policy=name,latency_ms=lat,side=side,n=int(mask.sum()),known=int(z.sum()),wins=int((z&(v>0)).sum()),net_cents=int(v[z].sum()),common=int(common.sum()),delta_cents=int((v[common]-bv[common]).sum()),lost_known=int((mask&bb&~k).sum()),new_known=int((mask&~bb&k).sum()),loss2=int((z&(v<=-200)).sum()),loss5=int((z&(v<=-500)).sum()),changed=int((mask&(rr!=r)).sum()),hold_ms=int((q['t'][e[z]]-q['t'][f[z]]).sum())))
 return reqs,rows,prob

def sample(d,f,s,r,q,m,c):
 n=len(f);idx=np.sort(np.random.default_rng(67100+m+CONFIGS.index(c)*100).choice(n,min(10000,n),False));np.savez_compressed(W/f'sample_{m}_{CONFIGS.index(c)}.npz',f=f[idx],s=s[idx],r=r[idx],days=q['t'][f[idx]]//86400000,**{k:a[idx] for k,a in zip(['x','o','y','g','strict'],d)})

def model(m,c):
 if m==1:return {},{},[],[]
 a=np.load(W/f'sample_{m-1}_{CONFIGS.index(c)}.npz');f,s,r,days=[a[k] for k in ['f','s','r','days']];d=tuple(a[k] for k in ['x','o','y','g','strict']);ud=np.unique(days);split=ud[max(1,int(.65*len(ud)))];models={};counts=[];pred={}
 for k in ['tick','joint']:
  models[k],cnt=fit_sample(d,days,split,k);counts += [(k,*x) for x in cnt];pred[k]=predict(d,models[k],k)
 q=raw(m-1);gaps=np.zeros(len(q),'i4');gaps[1:]=np.cumsum(np.diff(q['t'])>2000,dtype='i4');th,cal=calibrate(q,gaps,f,s,r,d,days,split,pred);return models,th,cal,counts

def qa(q,e,f,s,r,d,m):
 # Independent observed-prefix check on a physically truncated source and next-quote cash check for every saved landmark.
 x,o,y,g,strict=d;gap=np.zeros(len(q),'i4');gap[1:]=np.cumsum(np.diff(q['t'])>2000,dtype='i4');checks=0
 for j in range(S):
  v,k,_=grade(q,gap,f,s,o[:,j]);assert np.array_equal(k,y[:,j,0]!=NA);assert np.array_equal(v[k],y[:,j,0][k]);checks+=len(f)
 idx=np.sort(np.random.default_rng(m+991).choice(len(f),min(200,len(f)),False));cut=int(f[idx[len(idx)//2]]+100);idx=idx[f[idx]<cut];ep=lib.make(ptr(q[:cut]),cut);p=scan(ep,f[idx],s[idx],r[idx]);lib.destroy(ep);mask=p[1]>0;assert np.array_equal(p[1][mask],o[idx][mask]);np.testing.assert_array_equal(p[0][mask],x[idx][mask]);return checks,int(mask.sum())*F

def run(m):
 q=raw(m);gap=np.zeros(len(q),'i4');gap[1:]=np.cumsum(np.diff(q['t'])>2000,dtype='i4');e=lib.make(ptr(q),len(q));rows=[];atlasrows=[];probs=[];qars=[];save={};calrows=[];fitrows=[];modelsave={};thresholds={}
 h3=readzip('H03',f'refine_decisions_{m}.npz');h1=readzip('H01',f'decisions_{m:02}.npz')
 f,s=source(m,q);d=scan(e,f,s,np.full(len(f),-1,'i2'));atlasrows+=atlas(m,'source anchors',q,f,s,d);del d;print('source',m,len(f),flush=True)
 for c in CONFIGS:
  a=load_entries(m,c);f=a['fill_ordinal'].copy();s=a['side'].copy();assert np.array_equal(q['t'][f],a['fill_ms']) and np.array_equal(q['b'][f],a['fill_bid_cents']) and np.array_equal(q['a'][f],a['fill_ask_cents']);r=(h3['ordered_initial'] if c==CONFIGS[0] else h1[c.replace(' ','_')+'_timer28_request']).copy();d=scan(e,f,s,r);qars.append((m,c,*qa(q,e,f,s,r,d,m)));atlasrows+=atlas(m,c,q,f,s,d);models,th,cal,cnt=model(m,c);thresholds[c]=th
  for k,cc in models.items():
   for gg,v in cc.items():modelsave[f'{c}_{k}_{gg}']=v
  calrows += [(m,c,*x) for x in cal];fitrows += [(m,c,*x) for x in cnt];reqs,rr,pp=collect(q,gap,f,s,r,d,models,th,m,c);rows+=rr;probs+=pp;save.update({f'{c}_{k}':v for k,v in reqs.items()});sample(d,f,s,r,q,m,c);del d;print('replayed',m,c,len(f),flush=True)
 lib.destroy(e)
 files={f'month_{m}.csv':pd.DataFrame(rows),f'atlas_{m}.csv':pd.DataFrame(atlasrows),f'prob_{m}.csv':pd.DataFrame(probs,columns=['month','config','model','horizon','n','brier_sum','correct']),f'qa_{m}.csv':pd.DataFrame(qars,columns=['month','config','cash_checks','prefix_feature_checks']),f'cal_{m}.csv':pd.DataFrame(calrows,columns=['month','config','policy','threshold','changed_common','delta_cents','lost_known','lcb']),f'fit_{m}.csv':pd.DataFrame(fitrows,columns=['month','config','basis','group','head','n'])}
 for fn,df in files.items():df.to_csv(D/fn,index=False)
 np.savez_compressed(D/f'decisions_{m}.npz',**save);np.savez_compressed(D/f'models_{m}.npz',**modelsave);(D/f'thresholds_{m}.json').write_text(json.dumps(thresholds,indent=2));names=list(files)+[f'decisions_{m}.npz',f'models_{m}.npz',f'thresholds_{m}.json'];(D/f'completed_{m}.json').write_text(json.dumps({'month':m,'files':{n:sha(D/n) for n in names},'raw_sha256':sha(RAW/f'month{m:02}.bin')},indent=2));print('completed',m,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
