"""4O full-population transfer; fixed 4N coefficients and gates; no refit."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import pathlib,sys,importlib.util,numpy as np,pandas as pd,json
D=pathlib.Path(__file__).resolve().parent;B=D.parent
spec=importlib.util.spec_from_file_location('n4',B/'H06R4N/run.py');n4=importlib.util.module_from_spec(spec);spec.loader.exec_module(n4);h=n4.h;hh=n4.hh;CF=n4.CF;LAT=n4.LAT
CHUNK=10000

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');sf,ss,se=hh.f4.ledger(m,q);valid=(se>sf+1)&(q['t'][se]-q['t'][sf]<=30000)&(gap[se]==gap[sf]);gates=json.loads((B/'H06R4N'/f'gates_{m}.json').read_text());models={};teacher={};at=[];rows=[];qa=[];sav={}
 with np.load(B/'H06R4N'/f'models_{m}.npz') as z:
  for k in z.files:
   mode,g=k.rsplit('_',1)
   if mode=='teacher':teacher[int(g)]=z[k]
   else:models.setdefault(mode,{})[int(g)]=z[k]
 for c in ['source']+CF:
  if c=='source':f,s,r=sf[valid],ss[valid],se[valid]-sf[valid]-1
  else:
   d=h.load_entries(m,c);f=d['fill_ordinal'];s=d['side'];assert np.array_equal(q['t'][f],d['fill_ms']) and np.array_equal(q['b'][f],d['fill_bid_cents']) and np.array_equal(q['a'][f],d['fill_ask_cents']);r=np.load(B/'H06R4C'/f'decisions_{m}.npz')[c].astype('i4')
  req={'reference':r.copy()};checks=0;count=0;covered=0
  if c!='source':
   for mode in models:
    for role in n4.ROLES: req[mode+'_'+role]=r.copy()
    req[mode+'_combined']=r.copy()
  for lo in range(0,len(f),CHUNK):
   sl=slice(lo,min(lo+CHUNK,len(f)));z,full=n4.feature(q,f[sl],s[sl],r[sl]);at+=n4.atlas(z,m,c);count+=len(z['i']);covered+=int((z['y'][:,0]!=n4.NA).sum());
   if c=='source':continue
   for mode,co in models.items():
    keys=[mode+'_'+role for role in n4.ROLES];p=n4.predict(z,mode,co,teacher) if any(gates[k] is not None for k in keys) else None
    for k,role in zip(keys,n4.ROLES):
     if gates[k] is not None:req[k][sl]=n4.decide(z,p,gates[k],role)
    a,b=[req[k][sl] for k in keys];r0=r[sl];req[mode+'_combined'][sl]=np.where(a==r0,b,np.where(b==r0,a,np.minimum(a,b)))
  if c!='source':
   with np.load(B/'H06R4N'/f'decisions_{m}.npz') as old:
    ix=old[c+'_indices'];
    for k,rr in req.items():np.testing.assert_array_equal(rr[ix],old[c+'_'+k]);checks+=len(ix)
   for k,rr in req.items():
    for l in LAT:rows.append(dict(month=m,config=c,policy=k,lat=l,**hh.f4.score(q,gap,f,s,r,rr,np.ones(len(f),bool),l)))
    if k!='reference' and np.any(rr!=r):sav[c+'_'+k]=rr
  qa.append(dict(month=m,config=c,paths=len(f),events=count,complete=covered,sample_parity=checks,ledger_rows=len(sf) if c=='source' else 0));print(m,c,len(f),count,checks,flush=True)
 a=pd.DataFrame(at).groupby(['month','config','age_ms','group','pressure','velocity'],as_index=False).sum(numeric_only=True);a.to_csv(D/f'atlas_{m}.csv',index=False);pd.DataFrame(rows).to_csv(D/f'score_{m}.csv',index=False);pd.DataFrame(qa).to_csv(D/f'qa_{m}.csv',index=False);np.savez_compressed(D/f'changed_decisions_{m}.npz',**sav);names=[f'{k}_{m}.csv' for k in ['atlas','score','qa']]+[f'changed_decisions_{m}.npz'];(D/f'complete_{m}.json').write_text(json.dumps({k:h.sha(D/k) for k in names}));print('SEALED',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
