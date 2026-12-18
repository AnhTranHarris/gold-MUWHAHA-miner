"""Single-event H06R4D exact source witness, including boundary gates."""
import os,sys
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(D),str(D.parent/'runtime/triple_ledger_cumulative')]
os.environ['TL_SURFACE_VERIFY']='1'
from warm_lifecycle.surface_coop import install,STATS
import h06r4d_event_connection as s
ref,got=install();rng=np.random.default_rng(20261218)
q=np.zeros(2,[('t','i8'),('b','i4'),('a','i4')]);n=2400
for i in range(n):
    x=np.zeros((1,1,40),'f4')
    x[0,0,1]=rng.choice([0,.1,.5,.9,28000/30000,29000/30000,1.0,np.nextafter(np.float32(28000/30000),np.float32(0)),rng.random()])
    off=int(rng.integers(0,100));group=int(rng.integers(0,6));d=(x,np.array([[off]],'i4'),np.array([[group]],'i1'),np.zeros((1,1),'i4'),None,None,None)
    p=rng.uniform(-3000,3000,size=(1,1,7,2,6)).astype('f4')
    for k in (1,2,3,5):p[...,k]=rng.choice([0.,.22,.96,.97,1.,np.nextafter(np.float32(.96),np.float32(0)),np.nextafter(np.float32(.97),np.float32(1))],size=p.shape[:-1])
    p[...,4]=abs(p[...,4])
    # Equal/near thresholds, extreme and absent warm gates.
    e=rng.choice([0.,25.,50.,100.,np.nextafter(np.float32(25),np.float32(1)),np.nextafter(np.float32(50),np.float32(100))],size=(1,1,2)).astype('f4')
    gates={m+'_'+r:float(rng.choice([-25,0,10,25,50,100,1e9])) for m in s.MODES for r in s.ROLES}
    pred={m:(p.copy(),e.copy()) for m in s.MODES if i%5!=0 or m=='tick'}
    a=got(q,0,d,pred,gates);assert a.shape==(20,3)
assert STATS['original_events_compared']==n
print(dict(STATS))
