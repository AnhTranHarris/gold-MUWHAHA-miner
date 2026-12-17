"""Actual original frozen local models; exact 129-field packet parity
against original per-row deterministic cache, using generated causal data."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import ast,json,sys,time,types
from collections import Counter
import numpy as np,joblib
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'speed7'))
from maturity_online import MaturityOnline,Prefix
from test_maturity import original_and_step,generate
from target_cache import TargetCache
from local_transport import CompactLocal

def funcs(path,names):
    nodes=[n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name in names]
    for node in nodes:node.decorator_list=[]
    g={'np':np};exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(path),'exec'),g);return g

def load_owner(root):
    p=root/'v5_local_source.py'
    cls=next(x for x in ast.parse(p.read_text()).body if isinstance(x,ast.ClassDef) and x.name=='OriginalLocal')
    g=dict(ast=ast,json=json,np=np,joblib=joblib,Path=Path,original_functions=funcs)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[cls],type_ignores=[])),str(p),'exec'),g)
    return g['OriginalLocal'](root/'original_v5',root/'original_v4')

def main():
    root=Path(sys.argv[1]);owner=load_owner(root);old,step=original_and_step(root/'original_v5','local')
    reference=load_owner(root)
    prior_owner=load_owner(root);prior_owner.targets=TargetCache(prior_owner.targets)
    # Actual pinned Speed3 LocalLast with Speed7 online+target layer; use
    # original source unjitted step for both sides on this engineering host.
    class Local:
        def __init__(self,owner,old):
            self.owner=owner;self.old=old;self.prefix=Prefix();self.rows=[]
            self.online=MaturityOnline(old,'local',step,last_only=True)
    parent=D.parent/'speed3'/'v5_last.py'
    node=next(x for x in ast.parse(parent.read_text()).body if isinstance(x,ast.ClassDef) and x.name=='LocalLast')
    env=dict(np=np,Local=Local,Prefix=Prefix,STATS=Counter())
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(parent),'exec'),env)
    prior=env['LocalLast'](prior_owner,old);pcache={}
    owner.targets=TargetCache(owner.targets)
    compact=CompactLocal(owner,MaturityOnline(old,'local',step,last_only=True));rcache={}
    N=360;d=generate(N,827);rng=np.random.default_rng(71)
    raw=rng.normal(size=(N,30));raw[:,:8]=rng.random((N,8));raw[:,29]=rng.integers(0,24,N)
    seq=rng.normal(size=(N,210));y0=rng.integers(-500,600,(N,12),dtype='i4');y0[:,10:]=1
    meta=np.column_stack((d['dt'],d['t'],np.arange(N,dtype='i8')+1))
    checks=0;ref_time=c_time=prior_time=0.
    steps=[*range(1,301),300,301,302,303,304,210,211,305,306,307,308,309,310,311,312,313,314,315]
    for k,n in enumerate(steps):
        r=raw[:n].copy();s=seq[:n].copy();m=meta[:n].copy()
        m[-1,1]=m[-1,0]
        ready=d['available'][:n]<=m[-1,0];ll=np.where(ready[:,None],y0[:n],0).astype('i4');ll[-1]=0
        if k%11==0:s[-1,2]+=.1
        if k in (304,308):r[3,6]+=.1
        if k in (303,310):ll[2,3]+=19
        t0=time.perf_counter()
        expected=reference.prefix_cached(r,s,m,ll[:,:10].reshape(n,2,5),ll[:,10:].astype(bool),rcache)
        ref_time+=time.perf_counter()-t0
        t0=time.perf_counter()
        p=prior(np.vstack((r[:-1],r[-1:])),np.vstack((s[:-1],s[-1:])),np.vstack((m[:-1],m[-1:])),ll[:,:10].reshape(n,2,5),ll[:,10:].astype(bool),pcache)
        prior_time+=time.perf_counter()-t0;np.testing.assert_array_equal(p,expected)
        t0=time.perf_counter();got=compact(r[:-1],s[:-1],m[:-1],ll[:-1],r[-1:],s[-1:],m[-1:]);c_time+=time.perf_counter()-t0
        assert got.shape==(129,);np.testing.assert_array_equal(got,expected);checks+=got.size
    print(json.dumps(dict(scope='original frozen local model banks, generated chronological input/labels, exact original packet oracle',calls=len(steps),exact_values=checks,prior_static_cache_entries=len(pcache),candidate_static_cache_entries=len(compact.recent),reference_seconds=ref_time,speed7_seconds=prior_time,candidate_seconds=c_time,stats=dict(compact.stats)),indent=2))
if __name__=="__main__":main()
