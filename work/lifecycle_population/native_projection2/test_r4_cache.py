"""Compare all R4 learned-memory arrays and outputs for growing causal prefixes."""
from pathlib import Path
import sys,time,json
import numpy as np
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D.parent),str(D.parent.parent/'native_profit_baseline/wu03')]
import r4_memory
from native_projection2.startup_cache import install
from native_projection2.r4_cached import memory_last
rng=np.random.default_rng(20261218)
n=360
t=np.cumsum(rng.integers(30,950,size=n,dtype=np.int64))
dt=t+50
f=np.arange(n,dtype='i4')//2
kind=rng.integers(0,3,n,dtype='i4')
complete=rng.integers(0,2,n,dtype='i4')
gap=rng.integers(0,3000,n,dtype='i4')
x=rng.normal(0,1,(n,228)).astype('f4')
y=rng.normal(0,300,(n,2,12)).astype('f4')
net=rng.normal(0,200,(n,2)).astype('f4')
duration=rng.integers(-100,33000,(n,2),dtype='i8')
args=(t,dt,f,kind,complete,gap,x,y,net,duration)
old=r4_memory.step
new=install()
state=lambda:(np.zeros((2,3,4,243,4),'f8'),np.zeros((2,3,4,243),'i8'),0,-1)
states=[state(),state()]
timing=[0.,0.]; checks=0
for k in range(1,n+1):
    out=[]
    for j,fn in enumerate((old,new)):
        st,la,h,lf=states[j];start=time.perf_counter()
        result,h,lf=fn(*(a[:k] for a in args),st,la,h,lf)
        timing[j]+=time.perf_counter()-start;states[j]=(st,la,h,lf);out.append(result)
    assert out[0].tobytes()==out[1].tobytes()
    assert states[0][0].tobytes()==states[1][0].tobytes()
    assert states[0][1].tobytes()==states[1][1].tobytes()
    assert states[0][2:]==states[1][2:]
    checks+=1
print(json.dumps({'prefix_checks':checks,'old_cold_seconds':timing[0],'new_seconds':timing[1],'cache_hits':sum(new._cache_hits.values()),'cache_misses':sum(new._cache_misses.values()),'matured_rows':states[0][2]},indent=2))
