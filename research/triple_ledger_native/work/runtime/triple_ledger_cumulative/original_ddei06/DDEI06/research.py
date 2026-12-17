import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd,ctypes as C, pathlib,zipfile,sys,json,hashlib,time
D=pathlib.Path(__file__).resolve().parent; B=D.parent; W=pathlib.Path(os.getenv('DDEI_WORK','/tmp/ddeiwork')); RAW=pathlib.Path(os.getenv('DDEI_RAW','/tmp/ddeiraw')); FZ=W/'HybridGate_ENTRY_FREEZE_V21_20261128';sys.path.insert(0,str(FZ));from load_entries import load_entries,Q
S,F=64,78;LAT=[0,250,1000];CF=['R99 broad','R64 balanced','R61 broad','R120 volume broad'];L=C.CDLL(str(D/'events.so'));P=C.c_void_p;L.scan.argtypes=[P,C.c_int,P,P,P,C.c_int,P,P,P];ptr=lambda a:a.ctypes.data
FAMS={'control':np.arange(12),'geometry':np.arange(36),'geometry_equal':np.array([72+2*((i-12)//8)+(i-12)%8-5 if i>=12 and (i-12)%8 in (5,6) else i for i in range(36)]),'volatility':np.r_[0:12,36:44],'renewal':np.r_[0:12,44:52],'equilibrium':np.r_[0:12,52:60],'retention':np.r_[0:12,60:72],'geometry_ledger':np.arange(36)}
W.joinpath('06').mkdir(exist_ok=True); CACHE=W/'06'
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def raw(m):
 p=RAW/f'month{m:02}.bin';pins={pathlib.Path(n).name:h for h,n in [l.split() for l in (FZ/'audit/RAW_QUOTES.sha256').read_text().splitlines()]};assert sha(p)==pins[p.name];return np.memmap(p,dtype=Q,mode='r')
def grade(q,gap,f,s,r,lat):
 rr=f+r.astype('i4');safe=np.clip(rr,0,len(q)-1);e=rr+1
 if lat:e=np.maximum(e,np.searchsorted(q['t'],q['t'][safe]+lat))
 ee=np.clip(e,0,len(q)-1);known=(r>0)&(e<len(q))&(q['t'][ee]-q['t'][f]<=30000)&(gap[ee]==gap[f]);v=np.where(s==0,q['b'][ee]-q['a'][f]-2,q['b'][f]-q['a'][ee]-2);return v,known

def source(m,q,gap):
 p=next(B.glob('R9_JAN_COINEXX_HYPOTHETICAL*zip' if m==1 else 'R9_FEB_SEP_COINEXX*zip'))
 with zipfile.ZipFile(p) as z:
  n=next(x for x in z.namelist() if x.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'months/2026-{m:02}/' in x));a=pd.read_csv(z.open(n),usecols=['entry_quote_ordinal','exit_quote_ordinal','entry_time_msc','exit_time_msc','entry_bid_usd','entry_ask_usd','exit_bid_usd','exit_ask_usd','side'])
 f=(a.entry_quote_ordinal.to_numpy()-1).astype('i4');e=(a.exit_quote_ordinal.to_numpy()-1).astype('i4');s=(a.side=='SELL').to_numpy().astype('i1');
 for tag,ix in [('entry',f),('exit',e)]:
  assert np.array_equal(q['t'][ix],a[tag+'_time_msc']) and np.array_equal(q['b'][ix],np.rint(a[tag+'_bid_usd']*100)) and np.array_equal(q['a'][ix],np.rint(a[tag+'_ask_usd']*100))
 ok=(e>f+1)&(q['t'][e]-q['t'][f]<=30000)&(gap[e]==gap[f]);return f[ok],s[ok],(e-f-1)[ok],len(a)
def frozen(m,c,q):
 d=load_entries(m,c);f=d['fill_ordinal'];s=d['side'];assert np.array_equal(q['t'][f],d['fill_ms']);r=np.load(W/'H06R4C'/f'decisions_{m}.npz')[c].astype('i4')
 for folder,key in [('H06R4S',c+'_ledger_race_profit'),('H06R4X',c+'_ledger_profit')]:
  with np.load(W/folder/f'changes_{m}.npz') as z:
   if key+'_index' in z:r[z[key+'_index']]=z[key+'_request']
 return f,s,r

def scan(q,f,s,r):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');r=np.ascontiguousarray(r,'i4');x=np.zeros((len(f),S,F),'f4');o=np.full((len(f),S),-1,'i4');p=np.zeros((len(f),3),'i4');L.scan(ptr(q),len(q),ptr(f),ptr(s),ptr(r),len(f),ptr(x),ptr(o),ptr(p));return x,o,p

def prepare(q,gap,f,s,r,ix):
 f=f[ix];s=s[ix];r=r[ix];x,o,p=scan(q,f,s,r);i,j=np.where(o>0);x=x[i,j];o=o[i,j];f0=f[i];s0=s[i];at=f0+o;ref=x[:,9]>0;age=q['t'][at]-q['t'][f0];later=np.searchsorted(q['t'],q['t'][at]+2000)-f0;valid=~ref|(age+2000<=28000);req=np.where(ref,later,o).astype('i4');future_exists=(f0+req<len(q))&(req>0);safe=np.clip(f0+req,0,len(q)-1);req[~valid|~future_exists|(q['t'][safe]-q['t'][f0]>29000)]=-1
 base=[];bk=[];v=[];k=[]
 for lat in LAT:
  a,b=grade(q,gap,f,s,r,lat);base.append(a);bk.append(b);a,b=grade(q,gap,f0,s0,req,lat);v.append(a);k.append(b)
 base=np.stack(base,1);bk=np.stack(bk,1);v=np.stack(v,1);k=np.stack(k,1);delta=v-base[i];known=k.all(1)&bk[i].all(1);rel=np.where(p[:,0]>0,np.sign(np.where(s==0,p[:,1]-p[:,2],p[:,2]-p[:,1])),0);group=s0*4+(x[:,0]>0).astype('i1')*2+ref.astype('i1');day=q['t'][f]//86400000
 return dict(f=f,s=s,r=r,ix=ix,x=x,o=o,i=i,j=j,req=req,valid=valid,group=group,day=day,base=base,bk=bk,v=v,k=k,delta=delta,known=known,rel=rel)
def qa(q,gap,z):
 n=len(z['x']);checks=0;prefix=0;gen=np.random.default_rng(13)
 for k in gen.choice(n,min(n,20),replace=False):
  i=z['i'][k];f=z['f'][i];j=z['j'][k];o=z['o'][k];x,oo,_=scan(q[:f+o+1],z['f'][i:i+1],z['s'][i:i+1],z['r'][i:i+1]);assert oo[0,j]==o;np.testing.assert_array_equal(x[0,j],z['x'][k]);prefix+=F
  rr=z['req'][k]
  for l,lat in enumerate(LAT):
   e=f+rr+1
   if rr>0 and lat:
    while e<len(q) and q['t'][e]<q['t'][f+rr]+lat:e+=1
   ok=rr>0 and e<len(q) and q['t'][e]-q['t'][f]<=30000 and not np.any(np.diff(q['t'][f:e+1])>2000)
   assert ok==z['k'][k,l];
   if ok:assert z['v'][k,l]==(q['b'][e]-q['a'][f]-2 if z['s'][i]==0 else q['b'][f]-q['a'][e]-2)
   checks+=1
 return prefix,checks

def design(x,nm):
 b=np.tanh(x[:,FAMS[nm]]).astype('f4');return np.column_stack([np.ones(len(b),'f4'),b,b[:,1:]*b[:,1:],b[:,0:1]*b[:,1:]]).astype('f4')
def ridge(X,Y):
 if len(X)<80:return np.zeros((X.shape[1],Y.shape[1]),'f4')
 M=X.T@X;M.flat[::len(M)+1]+=max(10,len(X)*.025);return np.linalg.solve(M,X.T@Y).astype('f4')
def teacher(src,cut):
 co={}
 for g in range(8):
  ok=(src['group']==g)&src['known']&(src['day'][src['i']]<cut)&src['valid'];co[g]=ridge(design(src['x'][ok],'geometry'),np.clip(src['delta'][ok]/100,-15,15).astype('f4'))
 return co

def feat(z,nm,mask,tc,g):
 X=design(z['x'][mask],nm)
 if nm=='geometry_ledger':X=np.column_stack([X,np.tanh(design(z['x'][mask],'geometry')@tc[g])]).astype('f4')
 return X

def fit(z,src):
 days=np.unique(z['day']);cut1=days[max(1,int(len(days)*.30))];cut2=days[max(2,int(len(days)*.65))];assert cut2>cut1;tc=teacher(src,cut1);co={};dv=z['day'][z['i']];train=(dv>=cut1)&(dv<cut2)
 for nm in FAMS:
  for g in range(8):
   mask=(z['group']==g)&train&z['valid']&z['known'];X=feat(z,nm,mask,tc,g);Y=np.clip(z['delta'][mask]/100,-15,15).astype('f4');co[nm,g]=ridge(X,Y)
 return tc,co,cut2

def pred(z,nm,tc,co):
 out=np.full(len(z['x']),-1e9,'f4')
 for g in range(8):
  ok=(z['group']==g)&z['valid'];X=feat(z,nm,ok,tc,g);out[ok]=(X@co[nm,g]).min(1)
 return out

def choose(z,p,ths):
 allow=(p>np.asarray(ths)[(z['group']%4)//2])&z['valid'];ii=np.flatnonzero(allow);best=np.full(len(z['f']),len(p),'i4');np.minimum.at(best,z['i'][ii],ii);hit=best<len(p);r=z['r'].copy();r[hit]=z['req'][best[hit]];return r

def score(q,gap,z,r,mask,lat):
 l=LAT.index(lat);v,k=grade(q,gap,z['f'],z['s'],r,lat);b=z['base'][:,l];bk=z['bk'][:,l];cm=mask&bk&k;d=v-b;return dict(n=int(mask.sum()),known=int((mask&k).sum()),cash=int(v[mask&k].sum()),delta=int(d[cm].sum()),sup_delta=int(d[cm&(z['rel']>0)].sum()),inf_delta=int(d[cm&(z['rel']<0)].sum()),lost=int((mask&bk&~k).sum()),new=int((mask&~bk&k).sum()),changes=int((mask&(r!=z['r'])).sum()),rescue=int((cm&(b<=0)&(v>0)).sum()),damage=int((cm&(b>0)&(v<=0)).sum()))

def calibrate(q,gap,z,tc,co,cut):
 mask=z['day']>=cut;gates={};rows=[]
 for nm in FAMS:
  p=pred(z,nm,tc,co);ths=[]
  for role in range(2):
   best=0;bt=1e9
   for t in [0,.10,.25,.50,1.0]:
    a=[1e9,1e9];a[role]=t;r=choose(z,p,a);sc=[score(q,gap,z,r,mask,l) for l in LAT];v=min(x['delta'] for x in sc);lost=max(x['lost'] for x in sc);n=sc[0]['changes'];rows.append(dict(model=nm,role=role,threshold=t,n=n,worst=v,lost=lost,nominal=sc[0]['delta']))
    if n>=20 and lost==0 and v>best:best=v;bt=t
   ths.append(bt)
  gates[nm]=ths
 return gates,rows

def sample(m,ci,n,kind):
 rng=np.random.default_rng(706000+m*100+ci);perm=rng.permutation(n);a=min(n,2000 if ci==0 else 700 if ci<4 else 1600);b=min(n-a,5000 if ci==0 else 1500 if ci<4 else 3000);return np.sort(perm[:a] if kind=='fit' else perm[a:a+b])

def savecache(m,z,src):
 for name,v in [('r99',z),('source',src)]:np.savez(CACHE/f'{m}_{name}.npz',**v)
def loadcache(m,name):
 with np.load(CACHE/f'{m}_{name}.npz') as z:return {k:z[k] for k in z.files}

def main(m):
 q=raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');rows=[];cal=[];qa_rows=[];atlas=[];sv={};co={};tc={};gates={nm:[1e9,1e9] for nm in FAMS}
 if m>1:
  z=loadcache(m-1,'r99');src=loadcache(m-1,'source');tc,co,cut=fit(z,src);pq=raw(m-1);pg=np.r_[0,np.cumsum(np.diff(pq['t'])>2000,dtype='i4')].astype('i4');gates,cal=calibrate(pq,pg,z,tc,co,cut);del z,src,pq,pg
 for ci,c in enumerate(CF+['source']):
  if c=='source':f,s,r,verified=source(m,q,gap)
  else:f,s,r=frozen(m,c,q);verified=len(f)
  for kind in ['fit','wide']:
   if kind=='wide' and m==1:continue
   ix=sample(m,ci,len(f),kind);z=prepare(q,gap,f,s,r,ix);pre,checks=qa(q,gap,z);qa_rows.append(dict(month=m,config=c,kind=kind,n=len(ix),source_verified=verified,events=len(z['x']),prefix=pre,checks=checks))
   if kind=='fit' and c=='R99 broad':fit_z=z
   if kind=='fit' and c=='source':fit_src=z
   # forensic source and frozen comparisons: events with confirmed 45c phase vs no confirmed; delta of 2s hold at reference event; early closure vs existing reference (source mapped exit).
   if kind=='wide':
    for rel in [-1,1]:
     for role in [0,1]:
      for phase in [0,1]:
       # phase uses selected-side confirmed swing direction; only confirmed 45c
       use=(z['rel'][z['i']]==rel)&((z['group']%4)//2==role)&(z['x'][:,20]>0)&((z['x'][:,21]>0)==bool(phase))&z['known']&(~(z['x'][:,9]>0));
       atlas.append(dict(month=m,config=c,relation=rel,role=role,aligned=phase,n=int(use.sum()),early_delta=int(z['delta'][use,0].sum()),early_better=int((use&(z['delta'][:,0]>0)).sum())))
   if c=='source':continue
   mask=np.ones(len(ix),bool);pol={'reference':z['r']}
   if m>1:
    for nm in FAMS:
     p=pred(z,nm,tc,co);a,b=gates[nm];pol[nm+'_profit']=choose(z,p,[1e9,b]);pol[nm+'_loss']=choose(z,p,[a,1e9]);pol[nm+'_combined']=choose(z,p,[a,b]);pol[nm+'_shadow']=choose(z,p,[0,0])
   for name,rr in pol.items():
    for lat in LAT:rows.append(dict(month=m,config=c,kind=kind,policy=name,lat=lat,**score(q,gap,z,rr,mask,lat)))
    if name!='reference' and not name.endswith('shadow'):
     ii=np.flatnonzero(rr!=z['r']);sv[c+'_'+kind+'_'+name+'_ix']=ix[ii];sv[c+'_'+kind+'_'+name+'_r']=rr[ii]
   print(m,c,kind,len(ix),len(z['x']),flush=True)
 savecache(m,fit_z,fit_src)
 for name,data in [('score',rows),('qa',qa_rows),('cal',cal),('atlas',atlas)]:pd.DataFrame(data).to_csv(D/f'{name}_{m}.csv',index=False)
 (D/f'gates_{m}.json').write_text(json.dumps(gates));np.savez_compressed(D/f'decisions_{m}.npz',**sv);np.savez_compressed(D/f'models_{m}.npz',**{f'{n}_{g}':v for (n,g),v in co.items()},**{f'teacher_{g}':v for g,v in tc.items()});files=[D/f'{k}_{m}.{ext}' for k,ext in [('score','csv'),('qa','csv'),('cal','csv'),('atlas','csv'),('gates','json'),('decisions','npz'),('models','npz')]];(D/f'complete_{m}.json').write_text(json.dumps({p.name:sha(p) for p in files}));print('SEALED',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
