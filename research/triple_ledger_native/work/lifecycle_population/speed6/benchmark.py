"""Engineering test using original frozen model banks and generated stress
inputs; not a trading or population report. No dependency on training."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import ast,json,time,sys,platform
from pathlib import Path
from types import SimpleNamespace
import numpy as np,joblib
from v5_prefix import Prefix,build
root=Path(sys.argv[1]);source=root/'research.py'
g={'np':np,**joblib.load(root/'authority.joblib')}
nodes=[n for n in ast.parse(source.read_text()).body if isinstance(n,ast.FunctionDef) and n.name in ('basis','features','online','score')]
for node in nodes:node.decorator_list=[]
exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(source),'exec'),g)
owner=SimpleNamespace(root=root,score=g['score'],au={k:g[k] for k in ('fit','scaler','ctxscale','experts','volcuts','trendcut')})
rng=np.random.default_rng(9182);N=100000
raw=rng.normal(size=(N,30));raw[:,:8]=rng.random((N,8));raw[:,29]=rng.integers(0,24,N)
raw[:,21:29]=rng.normal(g['ctxscale'].mean_,g['ctxscale'].scale_,(N,8))
t=np.arange(N,dtype='i8')*2000;meta=np.column_stack((t,t+1000,np.ones(N,dtype='i8')))
y=rng.integers(-4,5,(N,2,5),dtype='i4');v=np.ones((N,2),bool)
def unpack(r,m,y,v):
 return dict(ps=r[:,:5],base=r[:,5],opp=r[:,6:8],diff=r[:,8:21],context=r[:,21:29],hour=r[:,29].astype('i8'),t=m[:,1],dt=m[:,0],f=m[:,2],y=y,v=v)
def packet(r,a,s):
 result,group,pr,prob=s[:4];base=g['basis'](a)[-1:] if len(s)==4 else s[-1]
 names=list(result);sel=json.loads((root/'selection.json').read_text())['thresholds']
 return np.column_stack((np.zeros((1,342)),r[-1:],base,pr[-1:],group[-1:],*[x[-1:] for x in prob.values()],*[result[k][0][-1:] for k in names],*[result[k][1][-1:] for k in names],*[result[k][1][-1:]>=x for k in names for x in sel[k].values()]))
out={}
for tail in (False,True):
 c=Prefix(owner,tail);score=build(owner,c);checked=0;vec=0
 for n in [*range(1,101),128,153,156,220,100,101,102,257,258,259,260]:
  r=raw[:n].copy()
  if n in (156,102,259):r[2,20]+=.21
  if n%5==0:r[-1,20]+=.25
  a=unpack(r,meta[:n],y[:n],v[:n]);s=score(a,r);reference=g['score'](a)
  p=packet(r,a,s);q=packet(r,a,reference)
  assert p.shape==(1,492)
  np.testing.assert_array_equal(p,q);checked+=1;vec+=p.size
 # static timing at growing histories. Original full-shape baseline.
 c=Prefix(owner,tail);rows=[]
 for stop in (1000,10000,50000,100000):
  count=60
  a=unpack(raw[:stop-count],meta[:stop-count],y[:stop-count],v[:stop-count]);c.static(raw[:stop-count],a)
  def orig(r,a):
   z=g['basis'](a);p=1/(1+np.exp(-np.clip(z*np.array([e.coef_[0,0] for e in g['experts']])+np.array([e.intercept_[0] for e in g['experts']]),-40,40)))
   vol=np.digitize(a['context'][:,0],g['volcuts']);trend=g['trendcut'];tr=np.where(a['context'][:,1]<-trend,0,np.where(a['context'][:,1]>trend,2,1))
   group=(a['hour']//4)*9+vol*3+tr
   return z[-1:],p,group,*[g['fit'][name].predict_proba(g['features'](a,inter))[-1:,1] for name,inter in [('Static_fusion',False),('Context_authority',True)]]
  T0=T1=0.
  for n in range(stop-count+1,stop+1):
   r=raw[:n];a=unpack(r,meta[:n],y[:n],v[:n]);t0=time.perf_counter();base=orig(r,a);T0+=time.perf_counter()-t0
   t0=time.perf_counter();fast=c.static(r,a);T1+=time.perf_counter()-t0
   for x,z in zip(base,fast):np.testing.assert_array_equal(x,z)
  rows.append(dict(history_rows=stop,queries=count,reference_seconds=T0,candidate_seconds=T1,speedup=T0/T1))
 out[str(tail)]=dict(packets=checked,values=vec,static=rows)
print(json.dumps(dict(test='Frozen V5 models, generated stress rows; no trading claims',numpy=np.__version__,platform=platform.platform(),results=out),indent=2))
