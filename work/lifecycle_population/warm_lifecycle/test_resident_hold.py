"""Direct frozen-trace regression across every decision fold, both sides.
Only actual quote prefixes and original archived trace identities are used.
No training, new authority or performance grading.
"""
from pathlib import Path
from types import SimpleNamespace
import json,sys,time
import numpy as np
BASE=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(BASE/'runtime/triple_ledger_cumulative'))
sys.path.insert(0,str(BASE/'lifecycle_population'))
from h06r4r_pretraining import R,R4
from h06r4c_pretraining import immutable_npz,sha
from h02_reference_connection import freeze
from warm_lifecycle.resident_hold import build_trace,build_projection,same,STATS
native='--native' in sys.argv
orig=R['native_trace'];new=build_trace(orig,R4/'run.py',native=native)
project=build_projection(orig.__globals__['rawproj'],verify=True) if native else None
out=[]
for m in range(1,10):
    p=R4.parent/'H06R4P'/f'trace_{m}.npz'
    receipt=json.loads((p.parent/f'complete_{m}.json').read_text())
    assert sha(p)==receipt['trace_sha']
    z=immutable_npz(p);source=SimpleNamespace(month=m,z=z)
    raw=max(BASE.rglob(f'month{m:02}.bin'),key=lambda p:p.stat().st_size)
    assert sha(raw)==receipt['raw_sha'],(m,raw)
    q=np.memmap(raw,freeze.Q,'r')
    # Same causal prefix and selected immutable source identity in both calls.
    indices=np.linspace(0,len(z['f'])-1,5,dtype=int)
    cases=[]
    for j in indices:
        f=int(z['f'][j])
        if f+8>=len(q):continue
        for side in (0,1):
            cases.append((q[:f+8],dict(i=np.zeros(3,'i4'),f=np.array([f],'i4'),s=np.array([side],'i1'),ix=np.array([j],'i4'),off=np.array([1,3,7],'i4'))))
    assert cases
    a=b=0.
    for prefix,arg in cases:
        t=time.perf_counter();x=orig(prefix,arg,m);a+=time.perf_counter()-t
        t=time.perf_counter();y=new(prefix,arg,m,source);b+=time.perf_counter()-t
        same(x,y)
        if native and np.any(~z['fallback']):project(prefix,arg['f'][0]+arg['off'])
    out.append(dict(month=m,active_source=bool(np.any(~z['fallback'])),cases=len(cases),original_s=a,resident_s=b))
print(json.dumps(dict(native=native,folds=out,total_cases=sum(x['cases'] for x in out),counters=dict(STATS)),indent=2))
