"""V17 exact score packet: raw numerical boundaries, full frozen fold oracle."""
import os,sys,runpy
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
os.environ['TL_V17_SCORE_REUSE']='1';os.environ['TL_V17_SCORE_VERIFY']='1'
D=Path(__file__).resolve().parent;L=D.parent;R=L.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(R),str(L/'speed3'),str(L/'speed10'),str(L)]
import numpy as np
from warm_lifecycle.v17_score_reuse import native,reference,packet,STATS,exact
from warm_lifecycle.state_reuse import packet as design
rng=np.random.default_rng(1707)
for i in range(512):
    g=rng.normal(size=(1,6)).astype('f4');ac=rng.normal(size=(1,2)).astype('f4');vi=np.array([rng.uniform(0,1)],'f4')
    vals=rng.normal(size=(7,1,4)).astype('f4')
    if i%4==0:
        g[0,:4]=[0.,-0.,1e-44,-1e-44];ac[0]=[-0.,1e-44];vi[0]=[-0.,.5,1.,1e-44][i//4%4]
        vals[:2,0,:]=[[0.,-0.,1e-44,-1e-44],[-0.,1e-44,0.,-0.]]
    rt=[.84130026,.80501099][i%2]
    exact(native(g,ac,vi,vals,rt),reference(g,ac,vi,vals,rt),'native raw score boundaries')
    b=rng.normal(size=(1,211)).astype('f4')
    G=rng.normal(size=(269,4)).astype('f4');rows=design(b).reshape(7,1,269)
    assert packet(rows,G,g,ac,vi,rt) is not None
assert packet(rows[:,0,:],G,g,ac,vi,rt) is None
print('raw native float32 score packets: 512; independent batched products: 3584',dict(STATS),flush=True)
before=STATS.copy()
runpy.run_path(str(D/'test_state_reuse.py'),run_name='__main__')
assert STATS['side_schedule_packets']-before['side_schedule_packets']==4*(8*48+13)
assert STATS['products_verified']==7*STATS['side_schedule_packets']
assert STATS['score_fields_verified']==22*STATS['side_schedule_packets']
assert STATS['fallback']>before['fallback']
print('all frozen fold packets and fallback:',dict(STATS),flush=True)
