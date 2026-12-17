import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,ctypes as C,numpy as np,pandas as pd,json,importlib.util
D=pathlib.Path(__file__).resolve().parent;B=D.parent
spec=importlib.util.spec_from_file_location('contract4u',B/'H06R4U/run.py');u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u);h=u.h;CF=u.CF;LAT=u.LAT;ptr=u.ptr
L=C.CDLL(str(B/'H06R3/context.so'));L.equity.argtypes=[C.c_void_p]*4+[C.c_int,C.c_int,C.c_void_p]
def equity(q,f,s,e,k,day,m,c,policy):
 rows=[]
 for d in np.unique(day):
  ix=np.flatnonzero(day==d);bad=ix[~k[ix]];cut=int(f[bad[0]]) if len(bad) else len(q);pre=ix[f[ix]<cut];a=np.zeros(6,'i8');a[4]=-1
  if len(pre):
   ff=np.ascontiguousarray(f[pre],'i4');ss=np.ascontiguousarray(s[pre],'i1');ee=np.ascontiguousarray(e[pre],'i4');L.equity(ptr(q),ptr(ff),ptr(ss),ptr(ee),len(pre),cut,ptr(a))
  # Known subset is a conditional diagnostic only, not realizable account equity.
  v=ix[k[ix]];b=np.zeros(6,'i8');b[4]=-1
  if len(v):
   ff=np.ascontiguousarray(f[v],'i4');ss=np.ascontiguousarray(s[v],'i1');ee=np.ascontiguousarray(e[v],'i4');L.equity(ptr(q),ptr(ff),ptr(ss),ptr(ee),len(v),len(q),ptr(b))
  rows.append(dict(month=m,config=c,policy=policy,day=int(d),entries=len(ix),unknown=len(bad),censored=int(len(bad)>0),prefix_entries=len(pre),prefix_closed=int(a[3]),prefix_cash=int(a[0]),prefix_min=int(a[1]),prefix_dd=int(a[2]),prefix_breach60=int(a[1]<=-6000),prefix_breach300=int(a[1]<=-30000),known_subset_cash=int(b[0]),known_subset_min=int(b[1]),known_subset_dd=int(b[2])))
 return rows

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');gate=json.loads((B/'H06R4U'/f'gates_{m}.json').read_text()).get('ledger',{});co={};tc={};rows=[];qa=[];eq=[];sv={}
 with np.load(B/'H06R4U'/f'models_{m}.npz') as z:
  for k in z.files:
   mode,g,j=k.rsplit('_',2)
   if mode=='ledger':co[int(g),int(j)]=z[k]
   elif mode=='teacher':tc[int(g),int(j)]=z[k]
 for c in CF:
  d=h.load_entries(m,c);f=d['fill_ordinal'];s=d['side'];r=u.reference(m,c);n=len(f);a=r.copy();b=r.copy();choice=np.full(n,-1,'i2');events=0
  if any(v is not None for v in gate.values()):
   for lo in range(0,n,10000):
    hi=min(n,lo+10000);sl=slice(lo,hi);ff=f[sl];ss=s[sl];rr=r[sl];x,o,req,bar,_=u.scan(q,gap,ff,ss,rr);tr=u.trace(m,c,np.arange(lo,hi),ff,ss);z=dict(x=x,o=o,req=req,trace=tr,s=ss,r=rr,role=(x[:,0]>0).astype('i1'));j=u.select(z,u.predict(z,'ledger',tc,co),gate);choice[sl]=j;a[sl]=u.requests(z,np.where(z['role']==1,j,-1));b[sl]=u.requests(z,np.where(z['role']==0,j,-1));events+=int((o>0).sum())
  combo=np.where(a!=r,a,b);pol={'reference':r,'ledger_profit':a,'ledger_loss':b,'ledger_combined':combo};z=dict(f=f,s=s,r=r);check=0
  with np.load(B/'H06R4U'/f'decisions_{m}.npz') as sample:
   ix=sample[c+'_indices'];np.testing.assert_array_equal(r[ix],sample[c+'_reference']);check+=len(ix)
   if m>1:
    for k in ['ledger_profit','ledger_loss','ledger_combined']:
     np.testing.assert_array_equal(pol[k][ix],sample[c+'_'+k]);check+=len(ix)
  for nm,rr in pol.items():
   for lat in LAT:rows.append(dict(month=m,config=c,policy=nm,lat=lat,**u.score(q,gap,z,rr,np.ones(n,bool),lat)))
   if nm in ['reference','ledger_profit']:
    v,k,e=h.grade(q,gap,f,s,rr);eq+=equity(q,f,s,e,k,q['t'][f]//86400000,m,c,nm);assert sum(x['known_subset_cash'] for x in eq if x['config']==c and x['policy']==nm)==v[k].sum()
   ii=np.flatnonzero(rr!=r);sv[c+'_'+nm+'_index']=ii;sv[c+'_'+nm+'_request']=rr[ii]
  qa.append(dict(month=m,config=c,n=n,events=events,sample_parity=check));print(m,c,n,events,flush=True)
 for name,v in [('score',rows),('qa',qa),('equity',eq)]:pd.DataFrame(v).to_csv(D/f'{name}_{m}.csv',index=False)
 np.savez_compressed(D/f'changes_{m}.npz',**sv);files=[f'{x}_{m}.csv' for x in ['score','qa','equity']]+[f'changes_{m}.npz'];(D/f'complete_{m}.json').write_text(json.dumps({n:h.sha(D/n) for n in files}));print('SEALED',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
