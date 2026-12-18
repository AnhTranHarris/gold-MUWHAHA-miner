"""Boundary and exact transport fixtures; no market performance claims."""
import tempfile
from pathlib import Path
import numpy as np
from menu_efficiency import mature_count,bounded_cadence,durable_npz
rng=np.random.default_rng(20261218)
for seed in range(1000):
    t=np.cumsum(rng.integers(0,4000,500,dtype='i8'))
    q=np.empty(500,dtype=[('t','i8')]);q['t']=t
    fills=sorted(map(int,rng.choice(500,size=rng.integers(1,240),replace=False)))
    ev=rng.choice(500,size=rng.integers(1,80),replace=True)
    n=int(np.searchsorted(t[fills],int(t[-1])-26500,'left'))
    assert mature_count(q,fills,n//2)==n
    small=bounded_cadence(q,fills,ev)
    # Batch predictor always receives an array with at least one element.
    if not len(small):small=np.asarray(fills[:1],'i4')
    def cad(ff):
        k=np.searchsorted(ff,ev,'left');u=t[ff];now=t[ev]
        cols=[(k-np.searchsorted(u,now-w,'left')).astype('f4') for w in (1000,3000,7000,14000)]
        cols+=[np.minimum(30,np.where(k>0,(now-u[np.maximum(k-1,0)])*.001,30)).astype('f4')]
        return np.column_stack(cols)
    assert cad(fills).tobytes()==cad(small).tobytes(),seed
with tempfile.TemporaryDirectory() as d:
    a={'int':np.arange(1000,dtype='i4'),'float':rng.normal(size=(300,25)).astype('f4'),'empty':np.empty((0,65),'f4'),'scalar':np.asarray(30)}
    durable_npz(Path(d)/'new.npz',**a);np.savez_compressed(Path(d)/'ref.npz',**a)
    with np.load(Path(d)/'new.npz') as x,np.load(Path(d)/'ref.npz') as y:
        for k in a:assert x[k].tobytes()==y[k].tobytes()
print('1000 causal maturity/cadence boundary fixtures and lossless atomic NPZ: exact')
