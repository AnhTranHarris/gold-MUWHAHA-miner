import os,sys,time,json
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
ROOT=Path.cwd()
sys.path[:0]=[str(ROOT/'work/runtime/triple_ledger_cumulative'),str(ROOT/'work/lifecycle_population')]
import numpy as np
from h06r4b_source import B,D as BD
from h06r4d_source import E,D as SD
from warm_lifecycle.observer_forecasts import packet
from warm_lifecycle.state_reuse import exact,install_hazard_prediction
from h06r4b_event_connection import grid,grid_scan
from warm_lifecycle.incremental_grid import witness
from h02_reference_connection import freeze
orig,b=install_hazard_prediction(False)
q=np.memmap(ROOT/'recovery/wu31_received_m4.bin',freeze.Q,'r')
import csv
trades=list(csv.DictReader(open(ROOT/'work/lifecycle_population/warm_lifecycle/wu38_zstd45k/trades.csv')))
rng=np.random.default_rng(20261219); count=0;ref_s=0;native_s=0;rows=0
for mo in range(2,10):
    with np.load(BD/f'models_{mo}.npz') as bm,np.load(SD/f'models_{mo}.npz') as dm:
        bmod=dict(bm.items());dmod={m:(dm[m+'_surface'],dm[m+'_early']) for m in ('tick','structural')}
    tests=[]
    for g in range(6):
        for _ in range(30):tests.append((rng.normal(size=(1,1,40)).astype('f4'),g))
    if mo==4:
        for t in trades:
            f=int(t['fill_ordinal']);e=int(t['exit_ordinal'])
            for j in np.linspace(f+1,e,5,dtype='i4'):
                if j<=f:continue
                for side in (0,1):
                    x,o,g=witness(q,f,side,int(j),grid,grid_scan,False)
                    ix=np.flatnonzero(o[0]==j-f)
                    if len(ix)!=1:continue
                    k=int(ix[0]);tests.append((x[:,k:k+1].copy(),int(g[0,k])))
    for x,g in tests:
        o=np.ones((1,1),'i4');gr=np.array([[g]],'i1')
        db=(x,o,gr,None,None,None,None,None);dd=(x,o,gr,None,None,None,None)
        t=time.perf_counter();a=tuple(b(db,bmod[m],m) for m in ('cost','reanchor'))+tuple(E['predict'](dd,dmod[m],m) for m in ('tick','structural'));ref_s+=time.perf_counter()-t
        t=time.perf_counter();v=packet(x,g,bmod,dmod);native_s+=time.perf_counter()-t
        assert v is not None,(mo,g)
        for aa,vv in zip(a,v):
            for k,l in zip(aa,vv):exact(k,l,'fused observer math');count+=k.size
        rows+=1
print(json.dumps(dict(fields=count,events=rows,reference_seconds=ref_s,native_seconds=native_s,speedup=ref_s/native_s),indent=2))
