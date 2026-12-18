"""Exact independent H06R4B memory and threshold edge witness."""
import os,sys
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(D),str(D.parent/'runtime/triple_ledger_cumulative')]
os.environ['TL_HAZARD_COOP_VERIFY']='1'
from warm_lifecycle.hazard_coop import install,STATS,ROLES,MODES,GATE_NAMES
ref,got=install();rng=np.random.default_rng(20261218);n=2400
for i in range(n):
    x=np.zeros(40,'f4');x[1]=rng.choice([0.,.1,.5,.9,24000/30000,26000/30000,28000/30000,1.,rng.random()])
    p=rng.uniform(0,1,size=(1,1,6,4)).astype('f4');p/=p.sum(3,keepdims=True)
    if i%4==0:p[0,0,:,3]=rng.choice([np.float32(.2),np.nextafter(np.float32(.2),np.float32(0)),np.nextafter(np.float32(.2),np.float32(1))],size=6)
    dd=rng.choice([0.,-25.,25.,50.,100.,rng.uniform(-200,200)],size=(1,1,6)).astype('f4')
    early=np.array([[rng.choice([0.,25.,50.,75.,100.,rng.uniform(-200,200)])]],'f4')
    gates={k:float(rng.choice([0,10,25,50,100,1e9])) for k in GATE_NAMES}
    e={'x':x,'event':1+int(rng.integers(0,100)), 'fill':1,'g':int(rng.integers(0,6)),'mark':0,'forecasts':{m:(early,p,dd) for m in MODES if i%5 or m=='reanchor'}}
    mem=None if i%3==0 else rng.uniform(-100,100,size=(6,6,6))
    if mem is not None:mem[:,:,0]=rng.integers(0,1000,size=(6,6))
    a=got(e,gates,mem);assert a.shape==(30,2)
assert STATS['original_events_compared']==n
print(dict(STATS))
