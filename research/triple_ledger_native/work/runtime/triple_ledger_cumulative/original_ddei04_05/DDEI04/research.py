import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,ctypes as C,numpy as np,pandas as pd,json,importlib.util
D=pathlib.Path(__file__).resolve().parent;B=D.parent;W=pathlib.Path('/tmp/h06_work/ddei04');W.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('ddei_base',B/'DDEI01B/run.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a);h=a.h;CF=a.CF;LAT=[0,250,1000];NA=a.NA;S=a.S;ptr=lambda a:a.ctypes.data;P=C.c_void_p
G=C.CDLL(str(D/'geometry.so'));G.geom.argtypes=[P,C.c_int,P,P,P,C.c_int,C.c_int,P,P,P,P];R=C.CDLL(str(B/'H06R4T/trace.so'));R.scan.argtypes=[P,C.c_int,P,C.c_int,P,P,P];U=C.CDLL(str(D/'original99.so'));U.scan99.argtypes=[P,C.c_int,P,C.c_int,P]
MODES=['compact','original','quant','equal','fib','empirical','original_fib','ledger_fib'];
def rawfeatures(q,at):
 at=np.ascontiguousarray(at,'i4');f=np.ascontiguousarray(at+1,'i4');assert (f<len(q)).all();n=len(f);dc=np.empty((n,160),'f4');ev=np.empty((n,60),'f4');g=np.empty(n,'i4');r99=np.empty((n,140),'f4');R.scan(ptr(q),len(q),ptr(f),n,ptr(dc),ptr(ev),ptr(g));U.scan99(ptr(q),len(q),ptr(at),n,ptr(r99));return np.column_stack([ev,dc,r99]),g

def geometry(q,f,s,o):
 n=len(f);x=np.zeros((n,S,72),'f4');fb=np.zeros((n,S,48),'f4');eq=fb.copy();em=fb.copy();G.geom(ptr(q),len(q),ptr(f),ptr(s),ptr(o),n,S,ptr(x),ptr(fb),ptr(eq),ptr(em));return x,fb,eq,em

def prepare(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');pop=[];allat=[];qa=[]
 for ci,c in enumerate(['source']+CF):
  if ci==0:
   f,s,e=a.u.f4.ledger(m,q);v=(e>f+1)&(q['t'][e]-q['t'][f]<=30000)&(gap[e]==gap[f]);f,s,r=f[v],s[v],e[v]-f[v]-1
  else:
   d=h.load_entries(m,c);f=d['fill_ordinal'];s=d['side'];r=a.ref(m,c);assert np.array_equal(q['t'][f],d['fill_ms'])
  pool=np.arange(len(f));old=np.load(a.W/f'{m}_{ci}.npz')['ix'];pool=np.setdiff1d(pool,old,assume_unique=True);ix=np.sort(np.random.default_rng(202611280+m+ci*100).choice(pool,min(len(pool),3500 if ci==1 else 1500 if ci==0 else 1000),False));f=np.ascontiguousarray(f[ix],'i4');s=np.ascontiguousarray(s[ix],'i1');r=r[ix].astype('i4');x,o,y,p=a.scan(q,f,s);ok=(o>0)&((r[:,None]<=0)|(o<r[:,None]))&(f[:,None]+o<len(q)-1);o=np.where(ok,o,-1).astype('i4');quant,fb,eq,em=geometry(q,f,s,o);at=np.where(ok,f[:,None]+o,f[:,None]-1);allat.extend([f-1,at.ravel()]);pop.append(dict(ix=ix,f=f,s=s,r=r,x=x,o=o,y=y,p=p,quant=quant,fb=fb,eq=eq,em=em,at=at,day=q['t'][f]//86400000))
 at=np.unique(np.concatenate(allat));X,g=rawfeatures(q,at);assert np.isfinite(X).all()
 # Physical prefix check on original feature engines, plus local swing and completed-bar engine.
 check=at[np.linspace(0,len(at)//2,16,dtype=int)];pX,pg=rawfeatures(q[:int(check[-1])+2],check);np.testing.assert_array_equal(pX,X[np.searchsorted(at,check)]);np.testing.assert_array_equal(pg,g[np.searchsorted(at,check)]);prefix=len(check)*361
 for ci,z in enumerate(pop):
  f,s,o=z['f'],z['s'],z['o'];n=len(f);i,j=np.where(o>0);xx=X[np.searchsorted(at,z['at'])];entry=X[np.searchsorted(at,f-1)];z['orig']=xx;z['entry']=entry;z['formation']=g[np.searchsorted(at,z['at'])];z['entryform']=g[np.searchsorted(at,f-1)];z['trace']=a.u.trace(m,CF[ci-1],z['ix'],f,s) if ci else np.zeros((n,12),'f4');checks=0
  for k in np.linspace(0,len(i)-1,min(12,len(i)),dtype=int) if len(i) else []:
   ii,jj=i[k],j[k];cut=int(f[ii]+o[ii,jj])+1;oo=np.full((1,S),-1,'i4');oo[0,jj]=o[ii,jj];zz=geometry(q[:cut],f[ii:ii+1],s[ii:ii+1],oo)
   for v,name in zip(zz,['quant','fb','eq','em']):np.testing.assert_array_equal(v[0,jj],z[name][ii,jj]);checks+=v.shape[-1]
  # Direct executable actions: stop now and fixed 3s continuation, no future prices in decision feature.
  dt=q['t'][np.clip(f[:,None]+o,0,len(q)-1)];later=np.maximum(f[:,None]+o+1,np.searchsorted(q['t'],np.minimum(dt+3000,q['t'][f][:,None]+28000)))-f[:,None];later=np.where((o>0)&(later>o)&(f[:,None]+later<len(q)),later,-1).astype('i4');z['req']=np.stack([o,later],2);v=np.zeros((n,S,2,3),'i4');k=np.zeros_like(v,bool);base=[];bk=[]
  for l,lat in enumerate(LAT):
   b,b0,_=h.grade(q,gap,f,s,z['r'],lat);base.append(b);bk.append(b0)
   for j0 in range(S):
    for a0 in range(2):v[:,j0,a0,l],k[:,j0,a0,l],_=h.grade(q,gap,f,s,z['req'][:,j0,a0],lat)
  z.update(v=v,k=k,base=np.stack(base,1),bk=np.stack(bk,1));z.pop('at');np.savez(W/f'{m}_{ci}.npz',**z);qa.append(dict(month=m,config=(['source']+CF)[ci],paths=n,events=int((o>0).sum()),geometry_prefix=checks,original_prefix=prefix if ci==0 else 0));
 pd.DataFrame(qa).to_csv(D/f'qa_{m}.csv',index=False);print('PREPARED',m,qa,flush=True)

def load(m,ci):
 with np.load(W/f'{m}_{ci}.npz') as f:z={k:f[k] for k in f.files}
 z['role']=(z['x'][:,:,0]>0).astype('i1');z['group']=2*z['s'][:,None]+z['role'];z['rel']=np.sign(z['p'][np.arange(len(z['f'])),1+z['s']]-z['p'][np.arange(len(z['f'])),2-z['s']]);return z

def features(z,i,j,mode):
 base=z['x'][i,j];q=z['quant'][i,j];orig=z['orig'][i,j];entry=z['entry'][i];parts=[base];
 if mode in ('original','original_fib','ledger_fib'):
  parts.extend([orig,orig-entry,z['formation'][i,j,None]/3.,z['entryform'][i,None]/3.,z['trace'][i]])
 if mode in ('quant','equal','fib','empirical','original_fib','ledger_fib'):parts.append(q)
 if mode in ('fib','original_fib','ledger_fib'):parts.append(z['fb'][i,j])
 if mode=='equal':parts.append(z['eq'][i,j])
 if mode=='empirical':parts.append(z['em'][i,j])
 return np.column_stack(parts).astype('f4')

def fit(x,y,reg=.045):
 if y.ndim==1:y=y[:,None]
 mu=x.mean(0) if len(x) else np.zeros(x.shape[1],'f4');sd=np.maximum(x.std(0),.05) if len(x) else np.ones(x.shape[1],'f4');X=np.column_stack([np.ones(len(x),'f4'),np.clip((x-mu)/sd,-5,5)]);M=X.T@X;M.flat[::len(M)+1]+=max(15,reg*len(x));w=np.linalg.solve(M,X.T@y).astype('f4');return mu,sd,w

def pred(x,mod):
 mu,sd,w=mod;return w[0]+np.clip((x-mu)/sd,-5,5)@w[1:]

def labels(z,i,j):
 y=z['y'][i,j];return np.column_stack([z['rel'][i]>0,y[:,2]>y[:,3],y[:,4]==1,y[:,4]==-1,np.clip(y[:,0]-np.rint(100*z['x'][i,j,0]),-1500,1500)/100.,np.clip(y[:,1]-np.rint(100*z['x'][i,j,0]),-1500,1500)/100.]).astype('f4')

def aux(z,mask,mode):
 co={}
 for g in range(4):
  i,j=np.where(mask[:,None]&(z['o']>0)&(z['group']==g)&(z['y'][:,:,0]!=NA)&(z['p'][:,0,None]>0));co[g]=fit(features(z,i,j,mode),labels(z,i,j))
 return co

def xf(z,i,j,mode,teacher,g):
 x=features(z,i,j,mode)
 if mode=='ledger_fib':x=np.column_stack([x,pred(features(z,i,j,'fib'),teacher[g])])
 return x

def cashfit(z,mask,mode,teacher):
 co={}
 for g in range(4):
  i,j=np.where(mask[:,None]&(z['o']>0)&(z['group']==g));x=xf(z,i,j,mode,teacher,g)
  for k in range(2):
   good=z['k'][i,j,k].all(1)&z['bk'][i].all(1);delta=np.clip(z['v'][i,j,k]-z['base'][i],-1500,1500).astype('f4');strict=z['p'][i,0]>0;sup=z['rel'][i]>0;inf=z['rel'][i]<0
   # Decomposition learns unconditional signed cohort cash on strict paths, not retrospective label at inference.
   target=np.column_stack([delta,delta*(sup&strict)[:,None],delta*(inf&strict)[:,None]]);co[g,k]=(fit(x[good],target[good]),fit(x,z['k'][i,j,k].all(1).astype('f4')))
 return co

def values(z,mode,co,teacher):
 out=np.full((len(z['f']),S,2,2),-1e9,'f4')
 for g in range(4):
  i,j=np.where((z['o']>0)&(z['group']==g));x=xf(z,i,j,mode,teacher,g)
  for k in range(2):
   a,b=co[g,k];p=pred(x,a);good=pred(x,b)[:,0]>=.96;direct=p[:,:3].min(1);protect=(p[:,:3]+.5*np.minimum(p[:,3:6],0)).min(1);out[i,j,k,0]=np.where(good,direct,-1e9);out[i,j,k,1]=np.where(good,protect,-1e9)
 return out

def decide(z,v,ts,variant,role=-1):
 a=v[:,:,:,variant];p=a.max(2);threshold=np.where(z['role']==1,ts[1],ts[0]);mask=(p>threshold)&((z['role']==role) if role>=0 else True);hit=mask.any(1);j=mask.argmax(1);i=np.arange(len(j));return np.where(hit,z['req'][i,j,a.argmax(2)[i,j]],z['r']).astype('i4')

def score(q,gap,z,rr,mask,lat):
 v,k,_=h.grade(q,gap,z['f'],z['s'],rr,lat);l=LAT.index(lat);b=z['base'][:,l];bk=z['bk'][:,l];c=mask&k&bk;ds=v-b;strict=z['p'][:,0]>0;return dict(n=int(mask.sum()),known=int((mask&k).sum()),cash=int(v[mask&k].sum()),delta=int(ds[c].sum()),sup_delta=int(ds[c&strict&(z['rel']>0)].sum()),inf_delta=int(ds[c&strict&(z['rel']<0)].sum()),lost=int((mask&bk&~k).sum()),new=int((mask&~bk&k).sum()),changes=int((mask&(rr!=z['r'])).sum()),rescue=int((c&(b<=0)&(v>0)).sum()),damage=int((c&(b>0)&(v<=0)).sum()))

def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');co={};auxs={};gates={};cal=[];fore=[];rows=[];saved={};models={}
 if m>1:
  prev=h.raw(m-1);pg=np.r_[0,np.cumsum(np.diff(prev['t'])>2000,dtype='i4')].astype('i4');z=load(m-1,1);src=load(m-1,0);days=np.unique(z['day']);d1=days[max(1,int(.35*len(days)))];d2=days[max(2,int(.65*len(days)))];first=prev['t'][z['f']]<d1*86400000-32000;second=(z['day']>=d1)&(prev['t'][z['f']]<d2*86400000-32000);valid=z['day']>=d2;teacher=aux(src,prev['t'][src['f']]<d1*86400000-32000,'fib')
  for g,ww in teacher.items():
   for k,w in enumerate(ww):models[f'teacher_{g}_{k}']=w
  for mode in MODES:
   auxs[mode]=aux(z,first,mode);co[mode]=cashfit(z,second,mode,teacher);v=values(z,mode,co[mode],teacher)
   for g,ww in auxs[mode].items():
    for k,w in enumerate(ww):models[f'{mode}_aux_{g}_{k}']=w
   for (g,k),ww in co[mode].items():
    for j,mm in enumerate(ww):
     for l,w in enumerate(mm):models[f'{mode}_{g}_{k}_{j}_{l}']=w
   gates[mode]=[]
   for variant in range(2):
    ts=[]
    for role in range(2):
     best=0;tbest=1e10
     for t in [0,10,25,50,100]:
      rr=decide(z,v,[t,t],variant,role);ss=[score(prev,pg,z,rr,valid,lat) for lat in LAT];gain=min(x['delta'] for x in ss);cal.append(dict(month=m,mode=mode,variant=variant,role=role,threshold=t,changes=ss[0]['changes'],min_delta=gain,lost=max(x['lost'] for x in ss)))
      if ss[0]['changes']>=20 and max(x['lost'] for x in ss)==0 and gain>best:best=gain;tbest=t
     ts.append(tbest)
    gates[mode].append(ts)
   print('FIT',m,mode,gates[mode],flush=True)
  del prev,pg,z,src
 for ci,c in enumerate(CF,1):
  z=load(m,ci);n=len(z['f']);mask=np.ones(n,bool);pol={'reference':z['r']};saved[c+'_indices']=z['ix']
  if m>1:
   for mode in MODES:
    for g in range(4):
     i,j=np.where((z['o']>0)&(z['group']==g)&(z['y'][:,:,0]!=NA)&(z['p'][:,0,None]>0));p=pred(features(z,i,j,mode),auxs[mode][g]);y=labels(z,i,j);p[:,:4]=np.clip(p[:,:4],0,1);fore.append(dict(month=m,config=c,mode=mode,group=g,n=len(i),superior_brier=float(((p[:,0]-y[:,0])**2).sum()),fresh_brier=float(((p[:,1]-y[:,1])**2).sum()),fav_brier=float(((p[:,2]-y[:,2])**2).sum()),adverse_brier=float(((p[:,3]-y[:,3])**2).sum()),gain_abs=float(np.abs(p[:,4]-y[:,4]).sum()),loss_abs=float(np.abs(p[:,5]-y[:,5]).sum()),base_superior_brier=float(((.5-y[:,0])**2).sum())))
    v=values(z,mode,co[mode],teacher)
    for variant in range(2):
     for role,nm in [(-1,'combined'),(0,'loss'),(1,'profit')]:pol[f'{mode}_{variant}_{nm}']=decide(z,v,gates[mode][variant],variant,role)
  else:
   for mode in MODES:
    for variant in range(2):
     for nm in ['combined','loss','profit']:pol[f'{mode}_{variant}_{nm}']=z['r']
  for nm,rr in pol.items():
   saved[c+'_'+nm]=rr
   for lat in LAT:rows.append(dict(month=m,config=c,policy=nm,lat=lat,**score(q,gap,z,rr,mask,lat)))
  print('SCORE',m,c,n,flush=True)
 for k,val in [('score',rows),('cal',cal),('forecast',fore)]:pd.DataFrame(val).to_csv(D/f'{k}_{m}.csv',index=False)
 np.savez_compressed(D/f'model_{m}.npz',**models);np.savez_compressed(D/f'decisions_{m}.npz',**saved);(D/f'gates_{m}.json').write_text(json.dumps(gates));names=[f'{k}_{m}.csv' for k in ['score','cal','forecast','qa']]+[f'{k}_{m}.npz' for k in ['model','decisions']]+[f'gates_{m}.json'];(D/f'complete_{m}.json').write_text(json.dumps({n:h.sha(D/n) for n in names}));print('SEALED',m,flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);cmd=sys.argv[2] if len(sys.argv)>2 else 'both';
 if cmd in ('prepare','both'):prepare(m)
 if cmd in ('fit','both'):main(m)
