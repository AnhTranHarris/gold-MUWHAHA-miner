import os,sys,time,json,pathlib
import numpy as np
from types import SimpleNamespace
D=pathlib.Path(__file__).resolve().parent;W=D.parents[1]
sys.path[:0]=[str(W/'runtime/triple_ledger_cumulative'),str(W/'hold_wu03'),str(W/'hold_wu01')]
import downstream_exact as X
from protected_port import Protection
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
r=np.random.default_rng(20261218);os.environ['TL_WARM_PARITY']='1'
X.install_plerci()
checks=0
for month in (2,3,8):
 q=np.memmap(W/'runtime/tl_range05_scratch/raw'/f'month{month:02}.bin',Q,mode='r')[:60000]
 fills=np.sort(r.choice(len(q)-100,1500,replace=False)).tolist()
 for j in r.integers(1,len(q),2000):
  n=np.searchsorted(fills,j,'left');old=q['t'][np.asarray(fills[:n],'i4')];new=X.recent_protection_history(fills,q,j)
  def cadence(hist):
   now=q['t'][j];last=len(hist);return np.array([last-np.searchsorted(hist,now-w,'left') for w in (1000,3000,7000,14000)]+[min(30,(now-hist[-1])*.001) if last else 30.],'f4')
  X.checked(cadence(old),cadence(new));checks+=1
 for z in range(100):
  cut=int(r.integers(1000,len(q)));n=int(r.integers(1,7));f=np.sort(r.integers(1,cut-2,n,dtype='i4'))
  f=np.repeat(f,2);s=np.tile(np.array([0,1],'i1'),n)
  Protection.bind(SimpleNamespace(),q[:cut],f,s)
 # Independently verify singleton side-specific path.
 for z in range(20):
  cut=int(r.integers(1000,len(q)));f=np.array([cut-900],'i4');s=np.array([z%2],'i1')
  Protection.bind(SimpleNamespace(),q[:cut],f,s)
 print('month',month,'checks',checks,'bind',dict(X.STATS),flush=True)
(D/'plerci_fixture.json').write_text(json.dumps(dict(history_checks=checks,stats=dict(X.STATS)),indent=2))
