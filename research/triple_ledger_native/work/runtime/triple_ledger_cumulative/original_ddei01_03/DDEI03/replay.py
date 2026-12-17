import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import pathlib,sys,importlib.util,json,numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent
spec=importlib.util.spec_from_file_location('ddei_model',B/'DDEI02/model.py');m2=importlib.util.module_from_spec(spec);spec.loader.exec_module(m2);a=m2.a;h=a.h;CF=a.CF

def predict(z,models,gates,actual,teacher):
 pol={}
 for mode in m2.MODES:
  th=gates.get(mode,{})
  if not any(t is not None for t in th.values()):
   for role in ['profit','loss','combined']:pol[mode+'_'+role]=z['r'].copy()
   continue
  v=m2.pred(z,mode,models[mode],actual,teacher);p=v.max(2);act=v.argmax(2);ts=[1e10 if th.get(str(role)) is None else th[str(role)] for role in [0,1]]
  for role in [0,1]:pol[mode+('_profit' if role else '_loss')]=m2.decide(z,v,ts[role],role)
  mask=p>np.where(z['role']==1,ts[1],ts[0]);hit=mask.any(1);j=mask.argmax(1);i=np.arange(len(j));pol[mode+'_combined']=np.where(hit,z['req'][i,j,act[i,j]],z['r']).astype('i4')
 return pol

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');gates=json.loads((B/'DDEI02'/f'gates_{m}.json').read_text());mod={};actual={};teacher={}
 if m>1:
  with np.load(B/'DDEI02'/f'model_{m}.npz') as z:
   for g in range(4):actual[g]=z[f'actual_{g}'];teacher[g]=z[f'teacher_{g}']
   for mode in m2.MODES:
    mod[mode]={(g,k):(z[f'{mode}_{g}_{k}_cash'],z[f'{mode}_{g}_{k}_known']) for g in range(4) for k in range(2)}
 rows=[];qa=[];sv={};coh=[]
 for c in CF:
  d=h.load_entries(m,c);f=d['fill_ordinal'];s=d['side'];r=a.ref(m,c);n=len(f);pol={'reference':r.copy(),**{mode+'_'+role:r.copy() for mode in m2.MODES for role in ['profit','loss','combined']}};rel=np.zeros(n,'i1');strict=np.zeros(n,bool);events=0;tr=a.u.trace(m,c,np.arange(n),f,s)
  for lo in range(0,n,10000):
   hi=min(n,lo+10000);sl=slice(lo,hi);ff=f[sl];ss=s[sl];rr=r[sl];x,o,_,pair=a.scan(q,ff,ss,0);i=np.arange(len(ff));rel[sl]=np.sign(pair[i,1+ss]-pair[i,2-ss]);strict[sl]=pair[:,0]>0
   eligible=(o>0)&((rr[:,None]<=0)|(o<rr[:,None]));events+=int(eligible.sum());role=(x[:,:,0]>0).astype('i1');group=ss[:,None]*2+role;dt=q['t'][np.clip(ff[:,None]+o,0,len(q)-1)];later=np.maximum(ff[:,None]+o+1,np.searchsorted(q['t'],np.minimum(dt+3000,q['t'][ff][:,None]+28000)))-ff[:,None];later=np.where((o>0)&(later>o)&(ff[:,None]+later<len(q)),later,-1).astype('i4');req=np.stack([o,later],2)
   z=dict(f=ff,s=ss,r=rr,x=x,o=o,eligible=eligible,role=role,group=group,req=req,trace=np.repeat(tr[sl,None,:],a.S,axis=1))
   for nm,v in predict(z,mod,gates,actual,teacher).items():pol[nm][sl]=v
  checks=0
  with np.load(B/'DDEI02'/f'decisions_{m}.npz') as z:
   ix=z[c+'_index'];
   for nm,v in pol.items():np.testing.assert_array_equal(v[ix],z[c+'_'+nm]);checks+=len(ix)
  z=dict(f=f,s=s,r=r);mask=np.ones(n,bool)
  for nm,rr in pol.items():
   for lat in m2.LAT:rows.append(dict(month=m,config=c,policy=nm,lat=lat,**m2.score(q,gap,z,rr,mask,lat)))
   if c==CF[0]:
    for k in [-1,0,1]:coh.append(dict(month=m,config=c,policy=nm,relation=k,**m2.score(q,gap,z,rr,strict&(rel==k),0)))
   ii=np.flatnonzero(rr!=r);sv[c+'_'+nm+'_index']=ii.astype('i4');sv[c+'_'+nm+'_request']=rr[ii]
  qa.append(dict(month=m,config=c,entries=n,events=events,sample_parity=checks));print(m,c,n,checks,flush=True)
 for nm,v in [('score',rows),('qa',qa),('cohort',coh)]:pd.DataFrame(v).to_csv(D/f'{nm}_{m}.csv',index=False)
 np.savez_compressed(D/f'changes_{m}.npz',**sv);names=[f'{nm}_{m}.csv' for nm in ['score','qa','cohort']]+[f'changes_{m}.npz'];(D/f'complete_{m}.json').write_text(json.dumps({n:h.sha(D/n) for n in names}));print('SEALED',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
