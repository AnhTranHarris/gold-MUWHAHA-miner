import numpy as np
from warm_lifecycle.wu48_source_packet import install_owner,STATS
from v12_source import OriginalV12
from v13_source import OriginalV13
from v14_source import OriginalV14
rng=np.random.default_rng(48)
for n,K in [(12,OriginalV12),(13,OriginalV13),(14,OriginalV14)]:
 v=K();install_owner(v,n,True)
 for m in range(2,10):
  for _ in range(96):
   if n==12: v.static(m,np.array([rng.integers(0,4)]),rng.normal(size=(1,2,80)).astype('f4'),rng.normal(size=(1,60)).astype('f4'))
   else: v.static(m,np.array([rng.integers(0,4)]),np.array([rng.integers(0,64 if n==13 else 4096)]),rng.normal(size=(1,52 if n==13 else 72)).astype('f4'))
 print(n,STATS,flush=True)
