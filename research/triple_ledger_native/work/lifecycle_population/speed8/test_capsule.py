"""Actual original V5 source + frozen local banks, generated engineering
continuation. Component state only; no claimed whole native restart."""
from pathlib import Path
import tempfile,sys,json,os
import numpy as np
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'speed7'))
from test_local import load_owner
from maturity_online import MaturityOnline
from test_maturity import original_and_step,generate,inputs
from target_cache import TargetCache
from local_transport import CompactLocal
from capsule import save,restore

root=Path(sys.argv[1]);N=280;rng=np.random.default_rng(758);d=generate(N,827)
raw=rng.normal(size=(N,30));raw[:,:8]=rng.random((N,8));raw[:,29]=rng.integers(0,24,N)
seq=rng.normal(size=(N,210));yy=rng.integers(-500,600,(N,12),dtype='i4');yy[:,10:]=1
meta=np.column_stack((d['dt'],d['t'],np.arange(N,dtype='i8')+1))
go,gs=original_and_step(root/'original_v5','global');lo,ls=original_and_step(root/'original_v5','local')
def fresh():
    o=load_owner(root);o.targets=TargetCache(o.targets)
    g=MaturityOnline(go,'global',gs,last_only=True);l=MaturityOnline(lo,'local',ls,last_only=True)
    return g,l,CompactLocal(o,l)
def call_local(obj,n,mutate=False):
    r=raw[:n].copy();s=seq[:n].copy();m=meta[:n].copy();m[-1,1]=m[-1,0]
    if mutate:r[0,2]+=.1
    valid=d['available'][:n]<=m[-1,0];labels=np.where(valid[:,None],yy[:n],0).astype('i4');labels[-1]=0
    return obj(r[:-1],s[:-1],m[:-1],labels[:-1],r[-1:],s[-1:],m[-1:])
g,l,c=fresh();scope=b'engineering scope, source/tape witness'
cut=170
for n in range(1,cut+1):g(*inputs(d,n,'global'));call_local(c,n)
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/'state.npz';assert save(p,scope,cut,g,l,c)
    size=p.stat().st_size
    g2,l2,c2=fresh();rg,rc=restore(p,scope,cut,g2,l2,c2)
    checked=0
    for n in range(cut+1,N+1):
        a=inputs(d,n,'global')
        np.testing.assert_array_equal(g(*a),rg(*a))
        np.testing.assert_array_equal(call_local(c,n),call_local(rc,n));checked+=130
    rejected=[]
    for bad_scope,bad_frontier in ((b'other scope',cut),(scope,cut+1)):
        try:restore(p,bad_scope,bad_frontier,*fresh())
        except ValueError:rejected.append(True)
        else:raise AssertionError('Mismatched scope/frontier accepted')
    rg,rc=restore(p,scope,cut,*fresh())
    try:call_local(rc,cut+1,mutate=True)
    except ValueError:rejected.append(True)
    else:raise AssertionError('Changed native raw prefix accepted')
    a=list(inputs(d,cut+1,'global'));a[0]=a[0].copy();a[0][0,0]+=.1
    try:rg(*a)
    except ValueError:rejected.append(True)
    else:raise AssertionError('Changed adaptive static prefix accepted')
    rg,rc=restore(p,scope,cut,*fresh())
    a=list(inputs(d,cut+1,'global'));a[3]=a[3].copy();a[3][0]=~a[3][0]
    try:rg(*a)
    except ValueError:rejected.append(True)
    else:raise AssertionError('Changed consumed label prefix accepted')
    print(json.dumps(dict(scope='V5 local/global component-only capsule; generated test, real source and local model banks',frontier=cut,continued_queries=N-cut,identical_output_values=checked,capsule_bytes=size,wrong_scope_frontier_or_prefix_rejections=sum(rejected),native_heap_serialized=False),indent=2))
