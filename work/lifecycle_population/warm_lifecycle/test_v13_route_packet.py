import os,sys,json,time
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
D=Path(__file__).resolve().parent;L=D.parent;R=L.parent/'runtime/triple_ledger_cumulative';sys.path[:0]=[str(R),str(L)]
import numpy as np
from v13_source import OriginalV13
from warm_lifecycle.feature_packet_reuse import install_route13,STATS
from warm_lifecycle.formation_reuse import install13
a,b=OriginalV13(),OriginalV13();os.environ['TL_FEATURE_PACKET_REUSE']='0';install13(a,False);install13(b,False);install_route13(b);rng=np.random.default_rng(136992);times=[0,0]
# Stateful sequential routes with same, causally matured outcomes; reset owner each month.
for m in range(3,10):
 a.reset_stream(m);b.reset_stream(m)
 for k in range(240):
  dt=1769904000000+k*1700;t=dt+(2100 if k%9==0 else 70);f=k+1
  if k>=20:
   y=rng.integers(-800,1200,2,dtype='i4')
   for v in (a,b):
    for h in v.stream:assert v.streamlib.v13_router_mature(h,f-20,1,int(y[0]),int(y[1]))
  x=rng.uniform(-2,2,264).astype('f8' if k%2 else 'f4');p=rng.integers(-1,2,2,dtype='i4');pop=k%4;mask=k%64
  results=[None,None]
  for i in ((0,1) if k%2==0 else (1,0)):
   start=time.perf_counter_ns();results[i]=(a,b)[i].incremental(m,pop,mask,dt,t,k,f,x,p);times[i]+=time.perf_counter_ns()-start
  ref,got=results
  assert np.array_equal(got,ref),(m,k,got,ref)
print(json.dumps(dict(STATS,control_s=times[0]/1e9,candidate_s=times[1]/1e9,speed_gain_pct=100*(times[0]/times[1]-1)),indent=2))
