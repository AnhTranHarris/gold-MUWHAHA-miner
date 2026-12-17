"""Prior-month book-head normal equations, original basis/sampling/regularizer.
Archived outcomes are prior-month training inputs ONLY, never current-month inference.
"""
import os, pathlib, sys, json, ast
os.environ.update(OPENBLAS_NUM_THREADS='2',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2')
import numpy as np
from scipy.linalg import solve
D=pathlib.Path(__file__).resolve().parent; V=pathlib.Path('/tmp/hg_recover/entry_vaults'); V16=V/'AOVL30_v16_nonlinear_policy_value_research/AOVL30_v16';V12=V/'AOVL30_v12_independent_buy_sell_research/AOVL30_v12'
def defs(path,ns,env):
 t=ast.parse(path.read_text());nodes=[x for x in t.body if isinstance(x,ast.FunctionDef) and x.name in ns];exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),env);return env
rng=np.random.default_rng(1624); r99=defs(V16/'research.py',{'basis','sample'},dict(np=np,A=rng.normal(0,.15,(158,48)).astype('f4'),phase=rng.uniform(-np.pi,np.pi,48).astype('f4')))
r61=defs(V12/'research.py',{'basis','decode'},dict(np=np))
def normal(X,Y,reg,W):
 G=(X.T@X).astype('f8');G.flat[::len(G)+1]+=reg;G[0,0]-=reg-1;rhs=(X.T@Y).astype('f8');ww=solve(G,rhs,assume_a='pos').astype('f4');diff=float(np.max(np.abs(ww-W)));assert diff<2e-4,('original head normal equations mismatch',diff)
 return solve(G,np.eye(len(G)),assume_a='pos'),diff

def r99_hist(m):
 a=dict(np.load(f'/tmp/aovl16/input{m}.npz'));a['x']=np.memmap(f'/tmp/aovl16/x{m}.bin','f4','r').reshape(-1,140);y=np.memmap(f'/tmp/aovl16/y{m}.bin','i4','r').reshape(-1,5);n=len(y);p=a['p'][:,1]
 with np.load(V16/f'decisions_1_{m}.npz') as z:chosen=np.where(np.unpackbits(z['R97_volume_chosen'])[:n],np.unpackbits(z['R97_volume_sell'])[:n],-1).astype('i1')
 dt=a['dt'];t=a['t'];st=np.empty(n,'i4');slots=[-1]*3
 for i in range(n):
  free=[j for j,v in enumerate(slots) if v<dt[i]];st[i]=len(free)-1
  if chosen[i]>=0:
   assert free;slots[free[0]]=t[i]+30000
 end=dt<dt[-1]-125000;ok=end&(st>=0)&(t-dt<=2000);valid=y[:,0]>0;Y=y[:,1:3].astype('f4');known=np.where(valid[:,None],Y,0)/100;w=valid[:,None]&(Y>0);r=np.random.default_rng(8900+m);out=[]
 for s in (0,1):
  B=r99['basis'](a,s);sample=lambda i,n:r99['sample'](i,n,r)
  sample(np.flatnonzero(ok&(p>=0)),15000);sample(np.flatnonzero(ok&(p<0)),22000)
  k=sample(np.flatnonzero(end&(chosen==s)),16000);l=sample(np.flatnonzero(end&(chosen>=0)&valid&(Y.max(1)>0)&(Y[:,0]!=Y[:,1])),20000)
  out.append((B[k],np.column_stack([known[k,s],w[k,s]]).astype('f4'),B[l],(Y[l].argmax(1)==s).astype('f4')[:,None]));del B
 return out

def build99(m):
 h=[r99_hist(j) for j in range(max(1,m-3),m)];a={};diff={}
 with np.load(V16/f'policy_heads_1_{m}.npz') as z:
  for s in (0,1):
   for name,k in [('actual',0),('virtual',2)]:
    X=np.concatenate([v[s][k] for v in h]);Y=np.concatenate([v[s][k+1] for v in h]);key=f'{name}{s}';a[key],diff[key]=normal(X,Y,220,z[key]);del X,Y
 np.savez_compressed(D/f'geometry_r99_{m}.npz',**a);return diff
R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('group','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True)
E=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('reason','<i4'),('native','<i4'),('y','<i4',(2,))],align=True)
def build61(m):
 rng=np.random.default_rng(5728);h=[];v11=V/'AOVL30_v11_trajectory_opportunity_research/AOVL30_v11'
 for j in range(1,m):
  a=np.memmap(f'/tmp/aovl7/input{j}.bin',R,'r');e=np.memmap(f'/tmp/aovl11/e{j}.events',E,'r');y=np.concatenate([a['y'],e['y']]);valid=np.r_[a['valid'],e['valid']];g=np.r_[np.zeros(len(a),'i4'),e['reason']];dt=np.r_[a['dt'],e['dt']];t=np.r_[a['t'],e['t']];eligible=(valid>0)&(t+32000<max(dt));
  for k in range(4):
   ix=np.flatnonzero(eligible&(g==k))
   if len(ix):rng.choice(ix,min(len(ix),18000),False)
  for mode,name,key in [(0,'competitive','R55_polarity'),(1,'event','R51_quality')]:
   with np.load(v11/f'{name}_decisions_{mode}_{j}.npz') as z:base=np.r_[r61['decode'](z,key+'_native',len(a)),r61['decode'](z,key+'_event',len(e))]
   ix=np.flatnonzero(eligible&(base>=0));ix=rng.choice(ix,min(len(ix),24000),False)
   if mode==1 and j>=m-4:
    dc=np.concatenate([np.memmap(f'/tmp/aovl12/m{j}.native','f4','r').reshape(-1,2,80),np.memmap(f'/tmp/aovl12/m{j}.event','f4','r').reshape(-1,2,80)])[ix];x=np.concatenate([np.memmap(f'/tmp/aovl11/e{j}.native','f4','r').reshape(-1,60),np.memmap(f'/tmp/aovl11/e{j}.features','f4','r').reshape(-1,60)])[ix]
    h.append((y[ix],base[ix],[r61['basis'](dc,x,g[ix],s) for s in (0,1)]));del dc,x
 a={};diff={}
 with np.load(V12/f'heads_1_{m}.npz') as z:
  for s in (0,1):
   X=np.concatenate([v[2][s][v[1]==s] for v in h]);Y=np.concatenate([v[0][v[1]==s,s] for v in h]);key=f'actual{s}';a[key],diff[key]=normal(X,np.column_stack([Y>0,np.arcsinh(Y/100.),Y>20]).astype('f4'),200,z[f'{s}_actual']);del X,Y
   good=lambda v:(v[0].max(1)>0)&(v[0][:,0]!=v[0][:,1]);X=np.concatenate([v[2][s][good(v)] for v in h]);Y=np.concatenate([(v[0][good(v)].argmax(1)==s).astype('f4') for v in h]);key=f'virtual{s}';a[key],diff[key]=normal(X,Y,200,z[f'{s}_virtual']);del X,Y
 np.savez_compressed(D/f'geometry_r61_{m}.npz',**a);return diff
if __name__=='__main__':
 r={}
 for spec in sys.argv[1:]:
  typ,m=spec.split(':');m=int(m);r[spec]=(build99 if typ=='r99' else build61)(m);print(spec,r[spec],flush=True);(D/'normal_equations_verification.json').write_text(json.dumps(r,indent=2))
