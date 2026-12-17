"""Full-population transfer of two selected 4R specialists, with unchanged coefficients and gates."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,importlib.util,numpy as np,pandas as pd,json
D=pathlib.Path(__file__).resolve().parent;B=D.parent
spec=importlib.util.spec_from_file_location('r4',B/'H06R4R/run.py');r4=importlib.util.module_from_spec(spec);spec.loader.exec_module(r4);q4=r4.q4;h=r4.h;f4=r4.f4;CF=r4.CF;LAT=r4.LAT

def build(q,gap,f,s,r,ix,m,c,needtrace):
 x,o,_=q4.scan(q,gap,f,s,r,False);i,j=np.where(o>0);z=dict(f=f,s=s,r=r,ix=ix,i=i.astype('i4'),off=o[i,j],x=x[i,j]);z['g']=(s[i]*3+z['x'][:,11]).astype('i1');z['basis']=r4.design(z['x']);z['trace'],checks=r4.trace(q,z,m) if needtrace else (np.zeros((len(i),16),'f4'),0);return z,checks

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');rows=[];qa=[];save={};gates=json.loads((B/'H06R4R'/f'gates_{m}.json').read_text());co={};ah={};sh={}
 with np.load(B/'H06R4R'/f'models_{m}.npz') as z:
  for k in z.files:
   n,g=k.rsplit('_',1)
   if n=='actual_h':ah[int(g)]=z[k]
   elif n=='source_h':sh[int(g)]=z[k]
   else:co.setdefault(n,{})[int(g)]=z[k]
 for c in CF:
  d=h.load_entries(m,c);f=d['fill_ordinal'];s=d['side'];assert np.array_equal(q['t'][f],d['fill_ms']) and np.array_equal(q['b'][f],d['fill_bid_cents']) and np.array_equal(q['a'][f],d['fill_ask_cents']);r=np.load(B/'H06R4C'/f'decisions_{m}.npz')[c].astype('i4');a=r.copy();b=r.copy();pc=gates.get('ledger_race_profit');lc=gates.get('trace_race_loss') if c==CF[0] else None;prefix=0;events=0
  if pc is not None or lc is not None:
   for lo in range(0,len(f),10000):
    hi=min(lo+10000,len(f));sl=slice(lo,hi);z,checks=build(q,gap,f[sl],s[sl],r[sl],np.arange(lo,hi),m,c,lc is not None);prefix+=checks;events+=len(z['i']);ap=r4.hazardpred(z,ah);sp=r4.hazardpred(z,sh)
    if pc is not None:a[sl]=r4.decide(z,r4.policy(z,'ledger_race',ap,sp,co['ledger_race']),pc,'profit')
    if lc is not None:b[sl]=r4.decide(z,r4.policy(z,'trace_race',ap,sp,co['trace_race']),lc,'loss')
  req={'reference':r,'ledger_race_profit':a};checks=0
  if c==CF[0]:req.update(trace_race_loss=b,cooperation=np.where(a==r,b,np.where(b==r,a,np.minimum(a,b))))
  with np.load(B/'H06R4R'/f'decisions_{m}.npz') as old:
   ix=old[c+'_indices'];np.testing.assert_array_equal(r[ix],old[c+'_reference']);checks+=len(ix)
   for k in ['ledger_race_profit']+(['trace_race_loss'] if c==CF[0] else []):
    if c+'_'+k in old:np.testing.assert_array_equal(req[k][ix],old[c+'_'+k]);checks+=len(ix)
  for k,rr in req.items():
   for lat in LAT:rows.append(dict(month=m,config=c,policy=k,lat=lat,**f4.score(q,gap,f,s,r,rr,np.ones(len(f),bool),lat)))
   if k!='reference' and np.any(rr!=r):
    ix=np.flatnonzero(rr!=r);save[c+'_'+k+'_index']=ix.astype('i4');save[c+'_'+k+'_request']=rr[ix]
  qa.append(dict(month=m,config=c,paths=len(f),events=events,parity=checks,prefix=prefix));print(m,c,len(f),events,checks,flush=True)
 pd.DataFrame(rows).to_csv(D/f'score_{m}.csv',index=False);pd.DataFrame(qa).to_csv(D/f'qa_{m}.csv',index=False);np.savez_compressed(D/f'changes_{m}.npz',**save);(D/f'complete_{m}.json').write_text(json.dumps({n:h.sha(D/n) for n in [f'score_{m}.csv',f'qa_{m}.csv',f'changes_{m}.npz']}))
if __name__=='__main__':main(int(sys.argv[1]))
