import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,importlib.util,numpy as np,pandas as pd,json
D=pathlib.Path(__file__).resolve().parent;B=D.parent;spec=importlib.util.spec_from_file_location('ddei04',B/'DDEI04/research.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);h=p.h;CF=p.CF;LAT=p.LAT;S=p.S;MODES=p.MODES;NA=p.NA
# Unchanged selected individual policies and ablation controls; no refit.
POLS=['compact_0_profit','empirical_0_profit','ledger_fib_0_profit','original_0_loss','fib_0_combined','fib_1_combined','equal_0_combined','quant_0_combined','ledger_fib_0_combined','original_fib_0_combined']
def getmonth(m,q,gap):
 pop=[];allat=[]
 for ci,c in enumerate(['source']+CF):
  if ci==0:
   f,s,e=p.a.u.f4.ledger(m,q);v=(e>f+1)&(q['t'][e]-q['t'][f]<=30000)&(gap[e]==gap[f]);f,s,r=f[v],s[v],e[v]-f[v]-1
  else:
   d=h.load_entries(m,c);f=d['fill_ordinal'];s=d['side'];r=p.a.ref(m,c);assert np.array_equal(q['t'][f],d['fill_ms'])
  with np.load(p.a.W/f'{m}_{ci}.npz') as z:old=z['ix']
  with np.load(p.W/f'{m}_{ci}.npz') as z:old=np.union1d(old,z['ix'])
  pool=np.setdiff1d(np.arange(len(f)),old);ix=np.sort(np.random.default_rng(2026112850+m+ci*100).choice(pool,min(len(pool),7000 if ci==1 else 3000 if ci==0 else 2000),False));assert not np.intersect1d(ix,old).size;f=np.ascontiguousarray(f[ix],'i4');s=np.ascontiguousarray(s[ix],'i1');r=r[ix].astype('i4');x,o,y,pa=p.a.scan(q,f,s);ok=(o>0)&((r[:,None]<=0)|(o<r[:,None]))&(f[:,None]+o<len(q)-1);o=np.where(ok,o,-1).astype('i4');quant,fb,eq,em=p.geometry(q,f,s,o);at=np.where(ok,f[:,None]+o,f[:,None]-1);allat.extend([f-1,at.ravel()]);pop.append(dict(ix=ix,f=f,s=s,r=r,x=x,o=o,y=y,p=pa,quant=quant,fb=fb,eq=eq,em=em,at=at))
 at=np.unique(np.concatenate(allat));X,g=p.rawfeatures(q,at);return pop,at,X,g

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');pop,at,X,g=getmonth(m,q,gap);rows=[];fore=[];atlas=[];qa=[];dec={};model=np.load(B/'DDEI04'/f'model_{m}.npz');gates=json.loads((B/'DDEI04'/f'gates_{m}.json').read_text());teacher={k:tuple(model[f'teacher_{k}_{j}'] for j in range(3)) for k in range(4)};check=at[np.linspace(0,len(at)//2,8,dtype=int)];xx,gg=p.rawfeatures(q[:int(check[-1])+2],check);np.testing.assert_array_equal(xx,X[np.searchsorted(at,check)]);np.testing.assert_array_equal(gg,g[np.searchsorted(at,check)]);
 for ci,z in enumerate(pop):
  c=(['source']+CF)[ci];f,s,o=z['f'],z['s'],z['o'];n=len(f);z['orig']=X[np.searchsorted(at,z['at'])];z['entry']=X[np.searchsorted(at,f-1)];z['formation']=g[np.searchsorted(at,z['at'])];z['entryform']=g[np.searchsorted(at,f-1)];z['trace']=p.a.u.trace(m,c,z['ix'],f,s) if ci else np.zeros((n,12),'f4');z['role']=(z['x'][:,:,0]>0).astype('i1');z['group']=2*s[:,None]+z['role'];z['rel']=np.sign(z['p'][np.arange(n),1+s]-z['p'][np.arange(n),2-s]);i,j=np.where((o>0)&(z['y'][:,:,0]!=NA)&(z['p'][:,0,None]>0));checks=0
  # Widen evidence: conditional near confirmed-swing ratios at each clock and side, not trade authorization.
  for age in range(S):
   for side in [0,1]:
    for role in [0,1]:
     for rel in [-1,1]:
      mask=(j==age)&(s[i]==side)&(z['role'][i,j]==role)&(z['rel'][i]==rel);ii,jj=i[mask],j[mask];y=z['y'][ii,jj];v=z['x'][ii,jj,0]
      if not len(ii):continue
      # 45c swing confirmed price ratio; six matched price basis values (even index), best proximity. No unconfirmed swing used as a directional pattern.
      qv=z['quant'][ii,jj,64:68];# threshold45 block at offset64
      for name,key in [('fib','fb'),('equal','eq'),('empirical','em')]:
       prox=z[key][ii,jj,24:36:2].max(1);ok=(qv[:,0]!=0)&(prox>=np.exp(-4*.08));
       for near in [0,1]:
        w=(qv[:,0]!=0)&(ok==bool(near));atlas.append(dict(month=m,config=c,age=p.a.AGES[age],side=side,role=role,relation=rel,geometry=name,near=near,n=int(w.sum()),fav=int((w&(y[:,4]==1)).sum()),adverse=int((w&(y[:,4]==-1)).sum()),gain_c=int(np.rint(y[w,0]-v[w]*100).sum()),loss_c=int(np.rint(y[w,1]-v[w]*100).sum())))
  for mode in MODES:
   for k in range(4):
    ii,jj=np.where((o>0)&(z['group']==k)&(z['y'][:,:,0]!=NA)&(z['p'][:,0,None]>0));a=p.pred(p.features(z,ii,jj,mode),tuple(model[f'{mode}_aux_{k}_{l}'] for l in range(3)));y=p.labels(z,ii,jj);a[:,:4]=np.clip(a[:,:4],0,1);fore.append(dict(month=m,config=c,mode=mode,group=k,n=len(ii),superior_brier=float(((a[:,0]-y[:,0])**2).sum()),fresh_brier=float(((a[:,1]-y[:,1])**2).sum()),fav_brier=float(((a[:,2]-y[:,2])**2).sum()),adverse_brier=float(((a[:,3]-y[:,3])**2).sum()),gain_abs=float(np.abs(a[:,4]-y[:,4]).sum()),loss_abs=float(np.abs(a[:,5]-y[:,5]).sum())))
  if ci:
   dt=q['t'][np.clip(f[:,None]+o,0,len(q)-1)];later=np.maximum(f[:,None]+o+1,np.searchsorted(q['t'],np.minimum(dt+3000,q['t'][f][:,None]+28000)))-f[:,None];later=np.where((o>0)&(later>o)&(f[:,None]+later<len(q)),later,-1).astype('i4');z['req']=np.stack([o,later],2);base=[];bk=[]
   for lat in LAT:
    v,k,_=h.grade(q,gap,f,s,z['r'],lat);base.append(v);bk.append(k)
   z['base']=np.stack(base,1);z['bk']=np.stack(bk,1);mask=np.ones(n,bool);pol={'reference':z['r']};dec[c+'_indices']=z['ix'];dec[c+'_reference']=z['r']
   for name in POLS:
    mode,variant,role=name.rsplit('_',2);variant=int(variant);co={(k,a):tuple(tuple(model[f'{mode}_{k}_{a}_{j}_{l}'] for l in range(3)) for j in range(2)) for k in range(4) for a in range(2)};v=p.values(z,mode,co,teacher);rr=p.decide(z,v,gates[mode][variant],variant,{'profit':1,'loss':0,'combined':-1}[role]);pol[name]=rr
   for name,rr in pol.items():
    dec[c+'_'+name]=rr
    for lat in LAT:rows.append(dict(month=m,config=c,policy=name,lat=lat,**p.score(q,gap,z,rr,mask,lat)))
    # Independent scalar next-ordinal/latency cash verification on deterministic sample of requests.
    for ii in np.linspace(0,n-1,12,dtype=int):
     for lat in LAT:
      v,k,e=h.grade(q,gap,f[ii:ii+1],s[ii:ii+1],rr[ii:ii+1],lat);req=int(rr[ii]);u=int(f[ii]);j0=u+req;ok=req>0 and j0<len(q)-1
      if ok:
       e0=j0+1
       while e0<len(q) and q['t'][e0]<q['t'][j0]+lat:e0+=1
       ok=e0<len(q) and q['t'][e0]-q['t'][u]<=30000 and all(q['t'][j1]-q['t'][j1-1]<=2000 for j1 in range(u+1,e0+1));
       if ok:assert v[0]==(q['b'][e0]-q['a'][u]-2 if s[ii]==0 else q['b'][u]-q['a'][e0]-2)
      assert bool(k[0])==ok;checks+=1
  qa.append(dict(month=m,config=c,n=n,events=int((o>0).sum()),original_prefix=8*361 if ci==0 else 0,execution_checks=checks));print('WIDEN',m,c,n,checks,flush=True)
 for k,val in [('score',rows),('forecast',fore),('atlas',atlas),('qa',qa)]:pd.DataFrame(val).to_csv(D/f'{k}_{m}.csv',index=False)
 np.savez_compressed(D/f'decisions_{m}.npz',**dec);names=[f'{k}_{m}.csv' for k in ['score','forecast','atlas','qa']]+[f'decisions_{m}.npz'];(D/f'complete_{m}.json').write_text(json.dumps({n:h.sha(D/n) for n in names}));print('SEALED',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
