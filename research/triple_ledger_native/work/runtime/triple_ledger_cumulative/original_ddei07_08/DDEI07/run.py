import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',DDEI_RAW=os.environ.get('DDEI_RAW','/tmp/ddei07raw'))
import sys,pathlib,json,ctypes as C,hashlib,time
import numpy as np,pandas as pd
from sklearn.cluster import MiniBatchKMeans
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'DDEI06'));import research as R
L=C.CDLL(str(D/'morph.so'));L.morph.argtypes=[C.c_void_p,C.c_int]+[C.c_void_p]*5+[C.c_int,C.c_void_p];ptr=lambda a:a.ctypes.data
CACHE=R.W/'07';CACHE.mkdir(exist_ok=True)
FAMS=['control','renewal_clocks','ledger_morph','distribution','budget']
LAT=R.LAT
# Fixed basis: no future outcomes passed to inference.
BASE=np.arange(12);MOR=np.r_[0:12,12:36,44:52,60:72,78:102];CLOCK=np.r_[0:12,36:52,78:102];DISTR=np.r_[0:12,36:72,78:102]
def add(q,z):
 x=np.ascontiguousarray(z['x'],'f4');i=np.ascontiguousarray(z['i'],'i4');o=np.ascontiguousarray(z['o'],'i4');f=np.ascontiguousarray(z['f'],'i4');s=np.ascontiguousarray(z['s'],'i1');y=np.zeros((len(x),24),'f4');L.morph(ptr(q),len(q),ptr(f),ptr(s),ptr(i),ptr(o),ptr(x),len(x),ptr(y));z['morph']=y;z['entrytime']=q['t'][f];return z

def make(q,gap,f,s,r,ix):return add(q,R.prepare(q,gap,f,s,r,ix))
def feature(z,ix,cols):return np.tanh(np.column_stack((z['x'][ix],z['morph'][ix]))[:,cols]).astype('f4')
def basis(x):return np.column_stack((np.ones(len(x),'f4'),x,x[:,1:]**2,x[:,0:1]*x[:,1:])).astype('f4')
def ridge(X,Y):
 if len(X)<100:return np.zeros((X.shape[1],Y.shape[1]),'f4')
 M=X.T@X;M.flat[::len(M)+1]+=max(15,len(X)*.035);return np.linalg.solve(M,X.T@Y).astype('f4')
def choose_indices(m,ci,n):
 # exclude DDEI06 exact samples; three disjoint batches in current experiment
 old=np.r_[R.sample(m,ci,n,'fit'), R.sample(m,ci,n,'wide')];avail=np.setdiff1d(np.arange(n),old);p=np.random.default_rng(807000+m*100+ci).permutation(avail);a=3000 if ci==0 else 2200 if ci==4 else 0;b=1800 if ci==0 else 1200 if ci==4 else 600;c=5500 if ci==0 else 2600 if ci==4 else 1500;return [np.sort(p[:a]),np.sort(p[a:a+b]),np.sort(p[a+b:a+b+c])]
def savecache(m,z,src):
 for k,v in [('actual',z),('source',src)]:np.savez(CACHE/f'{m}_{k}.npz',**v)
def loadcache(m,k):
 with np.load(CACHE/f'{m}_{k}.npz') as a:return {k:a[k] for k in a.files}
def targs(z,ix):
 d=np.clip(z['delta'][ix]/100,-15,15);rel=z['rel'][z['i'][ix]];known=z['known'][ix];worst=d.min(1);# known-only cash estimates; extra coverage model fitted separately below
 return np.column_stack([d,(worst>0.25),(worst<-.25),np.minimum(worst,0),d*(rel[:,None]>0),d*(rel[:,None]<0)]).astype('f4')
def proto_fit(z,ix):
 x=feature(z,ix,MOR);Y=targs(z,ix);n=min(24,max(1,len(x)//80));
 if not len(x):return np.zeros((1,len(MOR)),'f4'),np.zeros((1,12),'f4')
 km=MiniBatchKMeans(n_clusters=n,random_state=172,batch_size=1024,n_init=1,max_iter=50).fit(x);cent=km.cluster_centers_.astype('f4');lab=km.labels_;globalmean=Y.mean(0);res=np.stack([(Y[lab==j].sum(0)+40*globalmean)/(np.sum(lab==j)+40) for j in range(n)]);return cent,res.astype('f4')
def proto_pred(x,c,v):
 d=np.maximum(0,(x*x).sum(1)[:,None]+(c*c).sum(1)[None,:]-2*x@c.T);w=np.exp(-(d-d.min(1)[:,None])/2);return (w@v)/w.sum(1)[:,None]
def build(z,nm,ix,teacher):
 cols=BASE if nm=='control' else CLOCK if nm=='renewal_clocks' else MOR if nm=='ledger_morph' else DISTR
 X=basis(feature(z,ix,cols))
 if nm=='ledger_morph':X=np.column_stack((X,np.tanh(proto_pred(feature(z,ix,MOR),*teacher)))).astype('f4')
 return X
def fit(z,src):
 days=np.unique(z['day']);c1=int(days[max(1,int(len(days)*.30))])*86400000;c2=int(days[max(2,int(len(days)*.65))])*86400000;T=z['entrytime'][z['i']];Ts=src['entrytime'][src['i']];mods={};teachers={}
 for g in range(8):
  si=np.flatnonzero((src['group']==g)&src['valid']&src['known']&(Ts<c1-30000));teachers[g]=proto_fit(src,si)
  sel=(z['group']==g)&z['valid']&(T>=c1)&(T<c2-30000);ix=np.flatnonzero(sel&z['known']);allix=np.flatnonzero(sel)
  for nm in FAMS:
   X=build(z,nm,ix,teachers[g]);co=ridge(X,targs(z,ix));cx=build(z,nm,allix,teachers[g]);ck=ridge(cx,z['known'][allix,None].astype('f4'));mods[nm,g]=(co,ck)
 return teachers,mods,c2

def predict(z,nm,teachers,mods):
 p=np.full(len(z['x']),-1e9,'f4');prob=np.zeros(len(p),'f4')
 for g in range(8):
  ix=np.flatnonzero((z['group']==g)&z['valid']);X=build(z,nm,ix,teachers[g]);co,ck=mods[nm,g];y=X@co;cov=np.clip((X@ck).ravel(),0,1);prob[ix]=cov;v=y[:,:3].min(1)
  if nm=='distribution':v=v+.35*np.minimum(y[:,5],0)-.10*np.clip(y[:,4],0,1) # downside semimean and loss probability
  if nm=='budget':v=v+.75*np.minimum(y[:,6:9].min(1),0) # superior-side economic contribution
  p[ix]=np.where(cov>=.90,v,-1e9)
 return p,prob

def gate(q,gap,z,teachers,mods,cut):
 mask=z['entrytime']>=cut;gates={};rows=[]
 for nm in FAMS:
  p,_=predict(z,nm,teachers,mods);ths=[]
  for role in range(2):
   bt=1e9;best=0
   for t in [0,.10,.25,.50,1.0]:
    a=[1e9]*2;a[role]=t;r=R.choose(z,p,a);sc=[R.score(q,gap,z,r,mask,l) for l in LAT];v=min(x['delta'] for x in sc);sup=min(x['sup_delta'] for x in sc);lost=max(x['lost'] for x in sc);n=sc[0]['changes'];rows.append(dict(model=nm,role=role,t=t,n=n,worst=v,sup=sup,lost=lost))
    if n>=25 and lost==0 and v>best and (nm!='budget' or sup>=0):best=v;bt=t
   ths.append(bt)
  gates[nm]=ths
 return gates,rows

def qa(q,gap,z):
 a,b=R.qa(q,gap,z);gen=np.random.default_rng(71);n=0
 for k in gen.choice(len(z['x']),min(15,len(z['x'])),replace=False):
  i=z['i'][k];f=z['f'][i];o=z['o'][k];small={'x':z['x'][k:k+1],'i':np.array([0]),'o':z['o'][k:k+1],'f':z['f'][i:i+1],'s':z['s'][i:i+1]};add(q[:f+o+1],small);np.testing.assert_array_equal(small['morph'][0],z['morph'][k]);n+=24
 return a,b,n

def main(m):
 q=R.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');rows=[];qs=[];cal=[];gates={};teachers={};mods={};sv={};atlas=[]
 if m>1:
  a=loadcache(m-1,'actual');b=loadcache(m-1,'source');teachers,mods,cut=fit(a,b);pq=R.raw(m-1);pg=np.r_[0,np.cumsum(np.diff(pq['t'])>2000,dtype='i4')].astype('i4');gates,cal=gate(pq,pg,a,teachers,mods,cut);del a,b,pq,pg
 for ci,c in enumerate(R.CF+['source']):
  if c=='source':f,s,r,nver=R.source(m,q,gap)
  else:f,s,r=R.frozen(m,c,q);nver=len(f)
  batches=choose_indices(m,ci,len(f))
  for kind,ix in zip(['fit','initial','wide'],batches):
   if len(ix)==0 or (m==1 and kind!='fit'):continue
   z=make(q,gap,f,s,r,ix);a,b,n=qa(q,gap,z);qs.append(dict(month=m,config=c,kind=kind,n=len(ix),verified=nver,events=len(z['x']),prefix=a,morph_prefix=n,execution=b));
   if kind=='fit':
    if ci==0:fit_z=z
    if ci==4:fit_src=z
    continue
   if c=='source':
    # descriptive held-out atlas by observed dominant renewal vs opposite, no retrospective labels in inference
    for rel in [-1,1]:
     for role in [0,1]:
      for phase in [-1,1]:
       use=(z['rel'][z['i']]==rel)&((z['group']%4)//2==role)&(np.sign(z['morph'][:,12])==phase)&z['known']&(~(z['x'][:,9]>0));d=z['delta'][use,0];atlas.append(dict(month=m,kind=kind,relation=rel,role=role,phase=phase,n=len(d),delta=int(d.sum()),better=int((d>0).sum())))
    continue
   mask=np.ones(len(ix),bool);pol={'reference':z['r']}
   for nm in FAMS:
    p,pr=predict(z,nm,teachers,mods);a,b=gates[nm];pol[nm+'_profit']=R.choose(z,p,[1e9,b]);pol[nm+'_loss']=R.choose(z,p,[a,1e9]);pol[nm+'_combined']=R.choose(z,p,[a,b]);
   for name,rr in pol.items():
    for lat in LAT:rows.append(dict(month=m,config=c,kind=kind,policy=name,lat=lat,**R.score(q,gap,z,rr,mask,lat)))
    if name!='reference':
     ii=np.flatnonzero(rr!=z['r']);sv[c+'_'+kind+'_'+name+'_ix']=ix[ii];sv[c+'_'+kind+'_'+name+'_r']=rr[ii]
   print(m,c,kind,len(ix),len(z['x']),flush=True)
 savecache(m,fit_z,fit_src)
 for name,data in [('score',rows),('qa',qs),('cal',cal),('atlas',atlas)]:pd.DataFrame(data).to_csv(D/f'{name}_{m}.csv',index=False)
 (D/f'gates_{m}.json').write_text(json.dumps(gates));np.savez_compressed(D/f'decisions_{m}.npz',**sv);np.savez_compressed(D/f'models_{m}.npz',**{f'{nm}_{g}_{j}':a for (nm,g),v in mods.items() for j,a in enumerate(v)},**{f'teacher_{g}_{j}':a for g,v in teachers.items() for j,a in enumerate(v)});files=[D/f'{k}_{m}.{ext}' for k,ext in [('score','csv'),('qa','csv'),('cal','csv'),('atlas','csv'),('gates','json'),('decisions','npz'),('models','npz')]];(D/f'complete_{m}.json').write_text(json.dumps({p.name:R.sha(p) for p in files}));print('SEALED',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
