"""Synthetic transport stress only; not a trading performance evaluation."""
import json
import numpy as np
import wu32_scanner_qc as qc
rng=np.random.default_rng(932);n=5000
q=np.empty(n,qc.QT)
d=rng.choice([0,1,90,600,1500,2300,60000],size=n,p=[.15,.1,.3,.1,.2,.14,.01])
q['t']=1780000000000+np.cumsum(d)
q['b']=450000+np.cumsum(rng.integers(-17,18,n))
q['a']=q['b']+rng.integers(2,50,n)
r,g=qc.cases(q,[])
print(json.dumps([qc.run('r61',q,r),qc.run('grid',q,g)],indent=2))
