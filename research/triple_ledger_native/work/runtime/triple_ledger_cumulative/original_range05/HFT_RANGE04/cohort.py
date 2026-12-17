import range04_model as R
import numpy as np,pandas as pd,ctypes as C,sys,pathlib,json,hashlib
D=R.D;U=R.U;M=R.M;r=U.r;T=pathlib.Path('/tmp/range04');O=D/'cohort';O.mkdir(exist_ok=True);L=C.CDLL(str(D/'cohort.so'));L.cohort.argtypes=[C.c_void_p]*4+[C.c_int,C.c_void_p];ptr=R.ptr
oldbase=R.base

def base(a,s):
 v=a['cohort'].reshape(-1,6,2,4)[:,:,([0,1] if s==0 else [1,0])].reshape(-1,48);return np.ascontiguousarray(np.column_stack([oldbase(a,s),np.tanh(v)]),'f4')
R.base=base

def load(m):
 a=U.load(m);p=T/f'cohort{m}.npy';qa=O/f'cohort_qa_{m}.json'
 if not p.exists():
  q=r.raw(m);gap=np.ascontiguousarray(np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')],'i4');f=np.ascontiguousarray(a['f'],'i4');s=np.ascontiguousarray(a['s'],'i1');x=np.zeros((len(s),48),'f4');L.cohort(ptr(q),ptr(gap),ptr(f),ptr(s),len(s),ptr(x));checks=0
  for i in np.random.default_rng(10800+m).choice(len(f),32,replace=False):
   d=f[i]-1;ix=np.flatnonzero((np.arange(i)<i)&(f[:i]<=d)&(gap[f[:i]]==gap[d])&(q['t'][d]-q['t'][f[:i]]<=26500));v=np.zeros((6,2,4),'f4')
   for w,ms in enumerate([250,1000,3000,7000,14000,26500]):
    for si in (0,1):
     j=ix[(q['t'][d]-q['t'][f[ix]]<=ms)&(s[ix]==si)];n=len(j);cash=(q['b'][d]-q['a'][f[j]]-2 if si==0 else q['b'][f[j]]-q['a'][d]-2);v[w,si]=[np.log1p(n),cash.sum()/100/max(n,1),(cash>0).sum()/max(n,1),(cash<=-50).sum()/max(n,1)]
   np.testing.assert_allclose(v.ravel(),x[i],rtol=1e-6,atol=1e-6);checks+=48
  np.save(p,x);qa.write_text(json.dumps(dict(month=m,checks=checks,paths=len(s),recent_7s=int((x[:,24:32][:,[0,4]]>0).any(1).sum()))))
 a['cohort']=np.load(p);return a

def score(a,c):
 p,u,t=R.predict(a,c);return {'cohort_cash':u[:,:,0],'cohort_economic':u[:,:,0]+.75*u[:,:,1]+.15*np.clip(u[:,:,4],0,1),'cohort_ledger':u[:,:,0]+.75*u[:,:,1]+.15*np.clip(u[:,:,4],0,1)+.2*t}
def run(m):
 a=load(m);n=len(a['s']);i=np.arange(n);s=a['s'];fallback=(s.copy(),a['rq'].copy(),np.full(n,-1,'i2'));pol={'strict':fallback};names=['cohort_cash','cohort_economic','cohort_ledger'];rows=[];co={}
 if m>1:
  old=load(m-1);hist=[load(j) if j!=m-1 else old for j in range(max(1,m-3),m)];c=R.fit(hist);pr=score(old,c);pn=score(a,c)
  for name in names:
   for strict in ([False,True] if name!='cohort_cash' else [False]):
    tag=name+('_loss_preserve' if strict else '');tab,rr=R.cal(old,R.nominate(old,pr[name]),strict);choice,score0=R.nominate(a,pn[name]);use=score0>tab[a['g'],s];pol[tag]=(np.where(use,choice//15,s).astype('i1'),np.where(use,a['req'][i,choice//15,choice%15],a['rq']).astype('i4'),np.where(use,choice,-1).astype('i2'));co[tag+'_threshold']=tab
    for row in rr:row.update(month=m,model=tag);rows.append(row)
  co.update(c);np.savez_compressed(O/f'fit_{m}.npz',**co);pd.DataFrame(rows).to_csv(O/f'cal_{m}.csv',index=False)
 else:
  for name in names:
   pol[name]=fallback
   if name!='cohort_cash':pol[name+'_loss_preserve']=fallback
 U.D=O;U.grade(m,a,pol);files=[O/'menu'/f'{k}_{m}.{e}' for k,e in [('score','csv'),('decisions','npz'),('period','csv.gz'),('side','csv'),('qa','csv')]];(O/f'done_{m}.json').write_text(json.dumps({str(f.relative_to(D)):hashlib.file_digest(f.open('rb'),'sha256').hexdigest() for f in files}));print('SEALED COHORT',m,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
