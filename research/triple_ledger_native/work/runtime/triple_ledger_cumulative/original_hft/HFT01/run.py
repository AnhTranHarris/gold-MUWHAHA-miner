import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',DDEI_RAW=os.getenv('DDEI_RAW','/tmp/ddei07raw'))
import sys,pathlib,ctypes as C,json,hashlib,time,zipfile
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent;sys.path.insert(0,str(B/'DDEI06'));import research as R
DIMS,A,L,H,M=96,11,3,7,8
DLL=C.CDLL(str(D/'native.so'));P=C.c_void_p;I=C.c_int;ptr=lambda a:a.ctypes.data
DLL.counts.argtypes=[P,I,P,I,P];DLL.extract.argtypes=[P,I,P,P,I]+[P]*8+[I];DLL.replay.argtypes=[P,I,P,P,I]+[P]*6+[I,I,P,P]
# extract has off,X,O,Y,K,Z,ZK,rel; replay off,X,O,P,act,thr
FAMILIES={'slow':np.r_[0:15,44:56,78:80,95:96], 'fast':np.arange(DIMS)}
MODES={'slow_roll':('slow',0,0,0),'fast_roll':('fast',0,0,0),'matrix_roll':('fast',1,0,0),'matrix_commit':('fast',1,1,0),'matrix_renew':('fast',1,2,0),'matrix_memory':('fast',1,0,1),'ledger_matrix':('ledger',1,2,0)}
DUR=np.array([0,250,500,1000,2000,500,1000,2000,5000,2000,5000]);HI=np.array([0,0,1,2,3,1,2,3,4,3,4]);LEVEL=np.array([.25,.5,1,2],dtype='f4');LAT=R.LAT
TMP=pathlib.Path('/tmp/hft_native');TMP.mkdir(exist_ok=True)
def sha(p):return R.sha(p)
def frozen(m,c,q):
 f,s,r=R.frozen(m,c,q);d=R.load_entries(m,c);assert np.array_equal(q['b'][f],d['fill_bid_cents']) and np.array_equal(q['a'][f],d['fill_ask_cents']);return f,s,r

def extract(q,f,s,labels=True):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');ct=np.zeros(len(f),'i4');DLL.counts(ptr(q),len(q),ptr(f),len(f),ptr(ct));off=np.r_[0,np.cumsum(ct,dtype='i8')];n=int(off[-1]);x=np.zeros((n,DIMS),'f4');o=np.zeros(n,'i4');rel=np.full(len(f),9,'i1');N=n if labels else 1;y=np.zeros((N,A,L),'i2');k=np.zeros((N,A,L),'u1');z=np.zeros((N,H,L,M),'i2');zk=np.zeros((N,H,L),'u1');DLL.extract(ptr(q),len(q),ptr(f),ptr(s),len(f),*map(ptr,(off,x,o,y,k,z,zk,rel)),int(labels));assert np.isfinite(x).all();return dict(f=f,s=s,off=off,x=x,o=o,y=y,k=k,z=z,zk=zk,rel=rel,i=np.repeat(np.arange(len(f),dtype='i4'),ct))
def subset(z,ids):
 # fit/validation subsets retain whole trade paths, no same-path overlap
 ids=np.asarray(ids,'i4');ct=np.diff(z['off'])[ids];row=np.concatenate([np.arange(z['off'][i],z['off'][i+1]) for i in ids]) if len(ids) else np.empty(0,'i8');out={k:z[k][ids] for k in ['f','s','r','ix','rel']};out['off']=np.r_[0,np.cumsum(ct,dtype='i8')];out['i']=np.repeat(np.arange(len(ids),dtype='i4'),ct)
 for k in ['x','o','y','k','z','zk']:out[k]=z[k][row]
 return out

def basis(x,kind):
 ix=FAMILIES['slow' if kind=='slow' else 'fast'];b=np.tanh(x[:,ix]);return np.column_stack((np.ones(len(x),'f4'),b,b[:,:12]**2,b[:,0:1]*b[:,1:13])).astype('f4')
def ridge(x,y,w=None):
 if len(x)<100:return np.zeros((x.shape[1],y.shape[1]),'f4')
 if w is None:xt=x.T
 else:xt=x.T*w
 a=xt@x;a.flat[::len(a)+1]+=max(20,len(x)*.004);return np.linalg.solve(a,xt@y).astype('f4')
def trainrows(z,q,cut,source=False):
 i=z['i'];f=z['f'][i];age=q['t'][f+z['o']]-q['t'][f];ok=(q['t'][f]<cut-32000)&((z['o']%5==1)|(age>=27500));
 if source:ok&=z['o']<z['r'][i]
 return np.flatnonzero(ok)
def fit(q,z,src,cut):
 models={};main=trainrows(z,q,cut);teacher=trainrows(src,q,cut,True)
 for fam in ('slow','fast','ledger'):
  for g in range(4):
   xs=[];ys=[];ks=[];zs=[];zks=[];ws=[]
   for data,rows,w in [(z,main,1.)]+([(src,teacher,.4)] if fam=='ledger' else []):
    ids=rows[(2*data['s'][data['i'][rows]]+(data['x'][rows,0]>0))==g];xs.append(basis(data['x'][ids],fam));ys.append(data['y'][ids]);ks.append(data['k'][ids].astype(bool));zs.append(data['z'][ids]);zks.append(data['zk'][ids].astype(bool));ws.append(np.full(len(ids),w,'f4'))
   X=np.concatenate(xs);Y=np.concatenate(ys).astype('f4')/100;K=np.concatenate(ks);Z=np.concatenate(zs);ZK=np.concatenate(zks);weight=np.concatenate(ws);d=Y[:,1:]-Y[:,:1];common=K[:,1:]&K[:,:1];coef=[];probs=[]
   # each action & delay fitted on observed execution only; separate coverage regression
   # Common contract coverage per delay is a training condition only. Fit all contract targets in one solve.
   coef=np.zeros((X.shape[1],A-1,L,9),'f4')
   for l in range(L):
    mask=common[:,:,l].all(1);v=d[mask,:,l];target=np.concatenate((np.clip(v,-10,10)[...,None],v[...,None]>=LEVEL,v[...,None]<=-LEVEL),axis=-1).astype('f4');coef[:,:,l,:]=ridge(X[mask],target.reshape(len(v),(A-1)*9),weight[mask]).reshape(X.shape[1],A-1,9)
   cov=ridge(X,common.reshape(len(X),-1).astype('f4'),weight)
   if fam!='slow':
    for h in range(H):
     for l in range(L):
      mask=ZK[:,h,l];probs.append(ridge(X[mask],Z[mask,h,l,:].astype('f4'),weight[mask]))
   models[fam,g]=(coef.reshape(X.shape[1],-1,9),cov,np.stack(probs,1) if probs else np.zeros((X.shape[1],0,M),'f4'))
 return models

def _predict(z,models):
 out={};n=len(z['x']);groups=2*z['s'][z['i']]+(z['x'][:,0]>0);diagn=[]
 for fam in ('slow','fast','ledger'):
  score=np.full((n,A-1),-100,'f4');mat=score.copy();pf=np.zeros((n,H,L,M),'f4') if fam!='slow' else None
  for g in range(4):
   ix=np.flatnonzero(groups==g);X=basis(z['x'][ix],fam);co,cov,pc=models[fam,g];a=(X@co.reshape(len(co),-1)).reshape(-1,A-1,L,9);coverage=(X@cov).reshape(-1,A-1,L);d=a[...,0];valid=coverage.min(2)>=.90;score[ix]=np.where(valid,d.min(2),-100)
   if fam!='slow':
    b=np.clip((X@pc.reshape(len(pc),-1)).reshape(-1,H,L,M),0,1);b[...,:4]=np.minimum.accumulate(b[...,:4],axis=-1);b[...,4:6]=np.minimum.accumulate(b[...,4:6],axis=-1);b[...,:6]=np.maximum.accumulate(b[...,:6],axis=1);total=np.maximum(1,b[...,6]+b[...,7]);b[...,6]/=total;b[...,7]/=total;pf[ix]=b
    p=np.clip(a[...,1:],0,1);p[...,:4]=np.minimum.accumulate(p[...,:4],axis=-1);p[...,4:]=np.minimum.accumulate(p[...,4:],axis=-1);width=np.array([.25,.25,.5,1.],dtype='f4');tail=((p[...,:4]-p[...,4:])*width).sum(-1)
    # integrated probability value is deliberately separate from direct cash model.
    # race probability adjustment uses matched horizon and adverse event (not hindsight state).
    race=b[:,HI[1:]][...,6]-b[:,HI[1:]][...,7];v=.65*d+.35*tail+.05*race
    mat[ix]=np.where(valid,v.min(2),-100)
  for k,sc in [('direct',score),('matrix',mat)]:
   if k=='matrix' and fam=='slow':continue
   act=np.argmax(sc,axis=1).astype('i1');p=sc[np.arange(n),act];act+=1;out[fam,k]=(np.ascontiguousarray(p,'f4'),np.ascontiguousarray(act,'i1'))
  # evaluation only, coverage label not input
  if pf is not None and len(z['z'])==n:
   for h in range(H):
    for l in range(L):
     ok=z['zk'][:,h,l].astype(bool);truth=z['z'][ok,h,l];pr=pf[ok,h,l];
     if len(truth):diagn.append(dict(fam=fam,h=h,lat=LAT[l],n=len(truth),brier=float(((pr-truth)**2).sum()),targets=int(truth[:,:4].sum()),expected=float(pr[:,:4].sum())))
  del pf
 return out,diagn

def predict(z,models):
 # bound intermediate prediction memory to 12000 rows; memory policies replay merged full streams later
 pieces={};diag=[]
 for lo in range(0,len(z['x']),12000):
  hi=min(lo+12000,len(z['x']));sub=dict(z);sub['x']=z['x'][lo:hi];sub['i']=z['i'][lo:hi];sub['z']=z['z'][lo:hi];sub['zk']=z['zk'][lo:hi];p,fc=_predict(sub,models);diag.extend(fc)
  for k,v in p.items():pieces.setdefault(k,[]).append(v)
 return {k:(np.concatenate([x[0] for x in v]),np.concatenate([x[1] for x in v])) for k,v in pieces.items()},diag

def replay(q,z,pred,policy,threshold):
 fam,mat,mode,mem=MODES[policy];p,a=pred[fam,'matrix' if mat else 'direct'];thr=np.ascontiguousarray(np.broadcast_to(threshold,(4,)),'f4');r=np.full(len(z['f']),-1,'i4');dg=np.zeros(4,'i8');DLL.replay(ptr(q),len(q),ptr(z['f']),ptr(z['s']),len(r),*map(ptr,(z['off'],z['x'],z['o'],p,a,thr)),mode,mem,ptr(r),ptr(dg));return r,dg

def score(q,gap,z,r,lat):
 b,bk=R.grade(q,gap,z['f'],z['s'],z['r'],lat);v,k=R.grade(q,gap,z['f'],z['s'],r,lat);common=bk&k;delta=v-b;return dict(n=len(r),known=int(k.sum()),baseknown=int(bk.sum()),cash=int(v[k].sum()),base=int(b[bk].sum()),delta=int(delta[common].sum()),lost=int((bk&~k).sum()),new=int((~bk&k).sum()),win=int((k&(v>0)).sum()),basewin=int((bk&(b>0)).sum()),grosswin=int(v[k&(v>0)].sum()),grossloss=int(v[k&(v<=0)].sum()),sup=int(delta[common&(z['rel']==1)].sum()),inf=int(delta[common&(z['rel']==-1)].sum()),hold_ms=int((q['t'][np.clip(z['f']+np.maximum(r,0),0,len(q)-1)]-q['t'][z['f']])[r>0].sum()),requests=int((r>0).sum()),rescued=int((common&(v>0)&(b<=0)).sum()),damaged=int((common&(v<=0)&(b>0)).sum()))
def calibrate(q,gap,z,models):
 pred,_=predict(z,models);gates={};rows=[]
 for policy in MODES:
  best=-1e30;best_t=0
  # predefined small grid; choose worst paired cash with missing execution penalty. No current month fit.
  for t in [-.12,-.05,0,.05,.12]:
   r,dg=replay(q,z,pred,policy,t);s=[score(q,gap,z,r,l) for l in LAT];v=min(a['delta']-100*a['lost'] for a in s);rows.append(dict(policy=policy,threshold=t,worst=v,nominal=s[0]['delta'],lost=s[0]['lost'],n=len(r)))
   if v>best:best=v;best_t=t
  gates[policy]=best_t
 return gates,rows

def qa(q,z,labels):
 rng=np.random.default_rng(2828);n=0;lab=0;events=0
 for i in rng.choice(len(z['f']),min(12,len(z['f'])),replace=False):
  a=z['f'][i];s=z['s'][i];lo,hi=z['off'][i:i+2];
  if hi==lo:continue
  for row in rng.choice(np.arange(lo,hi),min(3,hi-lo),replace=False):
   j=a+z['o'][row];p=extract(q[:j+1],np.array([a],'i4'),np.array([s],'i1'),False);np.testing.assert_array_equal(z['x'][row],p['x'][-1]);n+=DIMS;events+=1
   if not labels:continue
   # scalar contract and fill verification with independently constructed contiguous quote horizon
   e=a
   while e+1<len(q) and q['t'][e+1]<=q['t'][a]+30000 and q['t'][e+1]-q['t'][e]<=2000:e+=1
   cv=lambda u:int(q['b'][u]-q['a'][a]-2 if s==0 else q['b'][a]-q['a'][u]-2)
   for act in range(A):
    r=j if act==0 else -1
    if act:
     due=min(q['t'][a]+28000,q['t'][j]+DUR[act]);target=cv(j)+[0,0,0,0,0,25,50,100,200,25,50][act];stop=cv(j)-[0,0,0,0,0,25,50,50,100,50,100][act]
     if act==9:target=max(0,target)
     if act==10:target=max(300,target)
     for u in range(j+1,e+1):
      if q['t'][u]>=due or act>=5 and (cv(u)>=target or cv(u)<=stop):r=u;break
    for l,lat in enumerate(LAT):
     u=r+1
     if r>0:
      while u<=e and q['t'][u]<q['t'][r]+lat:u+=1
     known=r>0 and u<=e;assert known==bool(z['k'][row,act,l]);
     if known:assert z['y'][row,act,l]==cv(u)
     lab+=1
 return n,lab,events

def indices(m,ci,n):
 a=1800 if ci==0 else 800 if ci==4 else 0;b=1200 if ci==0 else 350 if ci<4 else 0;c=2800 if ci==0 else 650 if ci<4 else 0
 p=np.random.default_rng(910000+m*10+ci).permutation(n);return [np.sort(p[:a]),np.sort(p[a:a+b]),np.sort(p[a+b:a+b+c])]
def make(q,f,s,r,ix,labels=True):
 z=extract(q,f[ix],s[ix],labels);z['ix']=ix;z['r']=r[ix];return z

def cache(m,z,src):
 for key,d in [('fit',z),('src',src)]:np.savez(TMP/f'{key}_{m}.npz',**d)
def readcache(m,k):
 with np.load(TMP/f'{k}_{m}.npz') as z:return {i:z[i] for i in z.files}

def main(m,stage):
 begin=time.monotonic();q=R.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4')
 if stage=='fit':
  if m>1:
   pq=R.raw(m-1);pg=np.r_[0,np.cumsum(np.diff(pq['t'])>2000,dtype='i4')].astype('i4');z=readcache(m-1,'fit');src=readcache(m-1,'src');days=np.unique(pq['t'][z['f']]//86400000);cut=days[int(len(days)*.7)]*86400000;models=fit(pq,z,src,cut);valid=subset(z,np.flatnonzero(pq['t'][z['f']]>=cut));gates,cal=calibrate(pq,pg,valid,models);del z,src,valid,pq,pg
  else:models={};gates={};cal=[]
  (D/f'gates_{m}.json').write_text(json.dumps(gates));np.savez_compressed(D/f'models_{m}.npz',**{f'{fam}_{g}_{i}':v for (fam,g),co in models.items() for i,v in enumerate(co)});pd.DataFrame(cal).assign(month=m).to_csv(D/f'cal_{m}.csv',index=False)
  print('FIT',m,round(time.monotonic()-begin,2),flush=True);return
 if stage=='cache':
  qas=[]
  for ci in [0,4]:
   c=(R.CF+['source'])[ci]
   if ci==4:f,s,r,verified=R.source(m,q,gap)
   else:f,s,r=frozen(m,c,q);verified=len(f)
   ix=indices(m,ci,len(f))[0];z=make(q,f,s,r,ix);a,b,d=qa(q,z,True);qas.append(dict(config=c,kind='fit',n=len(ix),events=len(z['x']),prefix=a,labels=b,qa_events=d,verified=verified));np.savez(TMP/f'{"fit" if ci==0 else "src"}_{m}.npz',**z);del z
  pd.DataFrame(qas).assign(month=m).to_csv(D/f'qa_cache_{m}.csv',index=False);print('CACHE',m,round(time.monotonic()-begin,2),flush=True);return
 if stage=='seal':
  rows=[];qas=[pd.read_csv(D/f'qa_cache_{m}.csv')];fc=[];saved={}
  if m>1:
   for ci,c in enumerate(R.CF):
    for kind in ['initial','wide']:
     for name,ls in [('score',rows),('qa',qas),('forecast',fc)]:ls.append(pd.read_csv(D/f'{name}_{m}_{ci}_{kind}.csv'))
     with np.load(D/f'requests_{m}_{ci}_{kind}.npz') as z:saved.update({k:z[k] for k in z.files})
  for name,ls in [('score',rows),('qa',qas),('forecast',fc)]:
   (pd.concat(ls,ignore_index=True) if ls else pd.DataFrame({'month':[]})).to_csv(D/f'{name}_{m}.csv',index=False)
  np.savez_compressed(D/f'requests_{m}.npz',**saved);files=[D/f'{k}_{m}.{ext}' for k,ext in [('score','csv'),('qa','csv'),('forecast','csv'),('cal','csv'),('gates','json'),('models','npz'),('requests','npz')]];(D/f'complete_{m}.json').write_text(json.dumps({p.name:sha(p) for p in files}));print('SEALED',m,flush=True);return
 ci,kind=stage.split('_');ci=int(ci);c=R.CF[ci];f,s,r=frozen(m,c,q);ix=indices(m,ci,len(f))[1 if kind=='initial' else 2];z=make(q,f,s,r,ix);a,b,d=qa(q,z,True);qas=[dict(config=c,kind=kind,n=len(ix),events=len(z['x']),prefix=a,labels=b,qa_events=d,verified=len(f))]
 with np.load(D/f'models_{m}.npz') as mz:models={(fam,g):tuple(mz[f'{fam}_{g}_{i}'] for i in range(3)) for fam in ['slow','fast','ledger'] for g in range(4)}
 gates=json.loads((D/f'gates_{m}.json').read_text());pred,fc=predict(z,models);fore=[dict(config=c,kind=kind,**v) for v in fc];pol={'reference':(z['r'],np.zeros(4,'i8'))};rows=[];saved={c+'_'+kind+'_ix':ix}
 for name in MODES:pol[name]=replay(q,z,pred,name,gates[name])
 for name,(rr,dg) in pol.items():
  for lat in LAT:rows.append(dict(config=c,kind=kind,policy=name,lat=lat,actual_records=int(dg[0]),corrective_records=int(dg[1]),actual_seen=int(dg[2]),corrective_seen=int(dg[3]),**score(q,gap,z,rr,lat)))
  if name!='reference':saved[c+'_'+kind+'_'+name+'_r']=rr
 for name,records in [('score',rows),('qa',qas),('forecast',fore)]:pd.DataFrame(records).assign(month=m).to_csv(D/f'{name}_{m}_{ci}_{kind}.csv',index=False)
 np.savez_compressed(D/f'requests_{m}_{ci}_{kind}.npz',**saved);print('BATCH',m,c,kind,len(ix),len(z['x']),round(time.monotonic()-begin,2),flush=True)
if __name__=='__main__':main(int(sys.argv[1]),sys.argv[2])
