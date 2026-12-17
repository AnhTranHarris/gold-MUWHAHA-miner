import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',DDEI_RAW=os.getenv('DDEI_RAW','/tmp/ddei07raw'))
import sys,pathlib,importlib.util,json,ast,ctypes as C
import numpy as np,pandas as pd,lightgbm as lgb
D=pathlib.Path(__file__).resolve().parent;sp=importlib.util.spec_from_file_location('d14',D.parent/'DDEI14'/'run.py');J=importlib.util.module_from_spec(sp);sp.loader.exec_module(J);A=J.A;R=J.R
NAMES=['direct_0_profit','ledger_0_profit','ledger_1_profit'];BATCH=10000
L=C.CDLL(str(D/'engine_fast.so'));P=C.c_void_p;L.extract_fast.argtypes=[P,C.c_int,P,P,C.c_int]+[P]*7;ptr=lambda x:x.ctypes.data
def fast(q,f,s):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');n=len(f);x=np.zeros((n,8,46),'f4');o=np.full((n,8),-1,'i4');v=np.zeros((n,8,3),'i4');k=np.zeros((n,8,3),'i1');y=np.zeros((n,8,3,3,14),'i4');yk=np.zeros((n,8,3,3),'i1');rel=np.full(n,9,'i1');L.extract_fast(ptr(q),len(q),ptr(f),ptr(s),n,*map(ptr,(x,o,v,k,y,yk,rel)));return x,o,v,k.astype(bool),y,yk.astype(bool),rel


def main(m):
 q=R.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];out=[];qa=[];changes={}
 if m>1:
  pins=json.loads((J.D/f'complete_{m}.json').read_text());assert all(R.sha(J.D/p)==v for p,v in pins.items());v=json.loads((J.D/f'models_{m}.json').read_text());gt={ast.literal_eval(k):x for k,x in v['gates'].items()};mods={f:lgb.Booster(model_str=b) for f,b in v['models'].items() if f=='ledger'};T=v['temperatures'];co={};w=J.read(J.D/f'action_{m}.npz')
  for f in ['direct','ledger']:
   for role in (0,1):
    for s in (0,1):co[f,role,s]=tuple(w[f'{f}_{role}_{s}_{j}'] for j in range(2))
  saved=J.read(J.D/f'decisions_{m}.npz')
 else:gt={('direct',0):[1e9]*2,('ledger',0):[1e9]*2,('ledger',1):[1e9]*2}
 for ci,c in enumerate(R.CF):
  f,s,r,nver=A.source_or_frozen(m,c,q,gap);tr=A.trace(m,c,f,s);pol={n:r.copy() for n in NAMES};rel=np.full(len(f),9,'i1');active=[n for n in NAMES if gt[n.split('_')[0],int(n.split('_')[1])][1]<1e8];obs=0;feature_checks=0
  base=[];bk=[]
  for l in J.LAT:
   v,k=R.grade(q,gap,f,s,r,l);base.append(v);bk.append(k)
  base=np.stack(base,1);bk=np.stack(bk,1)
  if active:
   ix0=np.random.default_rng(1515+m).choice(len(f),min(100,len(f)),replace=False);aa=A.scan(q,f[ix0],s[ix0]);bb=fast(q,f[ix0],s[ix0]);np.testing.assert_array_equal(aa[0][:,J.AGES],bb[0][:,J.AGES]);np.testing.assert_array_equal(aa[1][:,J.AGES],bb[1][:,J.AGES]);np.testing.assert_array_equal(aa[-1],bb[-1]);feature_checks=len(ix0)*2*46
   for st in range(0,len(f),BATCH):
    e=min(st+BATCH,len(f));x,o,v,k,y,yk,rr=fast(q,f[st:e],s[st:e]);z=dict(f=f[st:e],s=s[st:e],r=r[st:e],x=x,o=o,v=v,k=k,y=y,yk=yk,rel=rr,trace=tr[st:e],base=base[st:e],bk=bk[st:e],time=q['t'][f[st:e]]);a=J.rows(q,z);rel[st:e]=rr;obs+=int(a['pre'].sum());
    if not len(a['i']):continue
    # identical action feature and coefficient equations, only evaluate active profit role
    p={}
    if any(n.startswith('ledger') for n in active):p['ledger']=np.stack([J.temp(mods['ledger'].predict(J.feat(a,'ledger',l),num_threads=2),T['ledger']) for l in (0,1)],1)
    for name in active:
     fam,pr,_=name.split('_');X=J.action_features(a,p,fam);val=np.full(len(X),-1e9);cov=np.zeros(len(X));
     for side in (0,1):
      k=(a['role']==1)&(a['side']==side);b,cc=co[fam,1,side];d=X[k]@b;val[k]=d[:,:3].min(1)+.5*np.minimum(0,d[:,3:].min(1));cov[k]=(X[k]@cc).ravel()
     val=np.where((cov>=.90)&a['pre'],val,-1e9);pol[name][st:e]=J.choose(z,a,val,[1e9,gt[fam,int(pr)][1]])
  parity=0
  if m>1:
   for wide in (False,True):
    ix=J.indices(m,ci,len(f),wide);kind='wide' if wide else 'initial'
    for n in NAMES:
     expected=r.copy();key=f'{c}_{kind}_{n}';expected[saved[key+'_ix']]=saved[key+'_r'];np.testing.assert_array_equal(pol[n][ix],expected[ix]);parity+=len(ix)
  z=dict(f=f,s=s,r=r,base=base,bk=bk,rel=rel)
  for n,p in pol.items():
   ix=np.flatnonzero(p!=r);changes[c+'_'+n+'_ix']=ix;changes[c+'_'+n+'_r']=p[ix]
   for l in J.LAT:
    sc=J.score(q,gap,z,p,np.ones(len(f),bool),l);out.append(dict(month=m,config=c,policy=n,lat=l,**sc,ref_cash=int(base[bk[:,J.LAT.index(l)],J.LAT.index(l)].sum()),ref_known=int(bk[:,J.LAT.index(l)].sum())))
  qa.append(dict(month=m,config=c,paths=len(f),active=len(active),observations=obs,parity=parity,verified=nver,feature_checks=feature_checks));print(m,c,len(f),active,parity,flush=True)
 for n,ls in [('score',out),('qa',qa)]:pd.DataFrame(ls).to_csv(D/f'{n}_{m}.csv',index=False)
 np.savez_compressed(D/f'changes_{m}.npz',**changes);files=[p for p in D.glob(f'*_{m}.*') if p.name!=f'complete_{m}.json'];(D/f'complete_{m}.json').write_text(json.dumps({p.name:R.sha(p) for p in files}));print('SEALED',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
