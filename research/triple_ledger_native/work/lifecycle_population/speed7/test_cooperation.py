"""Focused integration: real original frozen V5 models + Speed6 + Speed7,
generated causal label events, entire 492-field authority output."""
import ast,json,sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np,joblib
from maturity_online import MaturityOnline
from test_maturity import original_and_step,generate
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'speed6'))
from v5_prefix import Prefix,build

root=Path(sys.argv[1]);source=root/'research.py';g={'np':np,**joblib.load(root/'authority.joblib')}
nodes=[n for n in ast.parse(source.read_text()).body if isinstance(n,ast.FunctionDef) and n.name in ('basis','features','online','score')]
for node in nodes:node.decorator_list=[]
exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(source),'exec'),g)
orig,step=original_and_step(root,'global');ref=g['score']
owner=SimpleNamespace(root=root,score=ref,au={k:g[k] for k in ('fit','scaler','ctxscale','experts','volcuts','trendcut')})
n=200;rng=np.random.default_rng(615)
raw=rng.normal(size=(n,30));raw[:,:8]=rng.random((n,8));raw[:,29]=rng.integers(0,24,n)
raw[:,21:29]=rng.normal(g['ctxscale'].mean_,g['ctxscale'].scale_,(n,8))
d=generate(n,961);t=d['t'];dt=d['dt'];y0=rng.integers(-5,5,(n,2,5),dtype='i4')
thresholds=json.loads((root/'selection.json').read_text())['thresholds']
def packet(r,a,s):
    results,group,p,probs=s[:4];basis=s[-1] if len(s)==5 else g['basis'](a)[-1:]
    return np.column_stack((np.zeros((1,342)),r[-1:],basis,p[-1:],group[-1:],*[v[-1:] for v in probs.values()],*[results[k][0][-1:] for k in results],*[results[k][1][-1:] for k in results],*[results[k][1][-1:]>=x for k in results for x in thresholds[k].values()]))
receipt={}
for tail in (False,True):
    learned=MaturityOnline(orig,'global',step,last_only=True);cache=Prefix(owner,tail)
    g['online']=learned
    try:fast=build(owner,cache)
    finally:g['online']=orig
    checked=0
    for n in range(1,201):
        r=raw[:n];ready=d['available'][:n]<=dt[n-1];v=np.ones((n,2),bool);v[:,1]=ready
        y=np.where(ready[:,None,None],y0[:n],0).astype('i4')
        a=dict(ps=r[:,:5],base=r[:,5],opp=r[:,6:8],diff=r[:,8:21],context=r[:,21:29],hour=r[:,29].astype('i8'),t=t[:n],dt=dt[:n],f=np.arange(n,dtype='i4'),y=y,v=v)
        rr=packet(r,a,ref(a));ff=packet(r,a,fast(a,r))
        assert rr.shape==ff.shape==(1,492)
        np.testing.assert_array_equal(ff,rr);checked+=rr.size
    receipt[str(tail)]=dict(packets=200,identical_values=checked,online=dict(learned.stats))
print(json.dumps(receipt,indent=2))
