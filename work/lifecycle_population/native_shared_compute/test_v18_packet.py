from pathlib import Path
import sys,os,time,json
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D))
from v18_shared import packet
import numpy as np
rng=np.random.default_rng(20261218)
def old(p,sc,qual,probe,ps,g,th,pth):
    aa=[];cc=[]
    for mode in (0,1):
        base=p[mode]
        o=[]
        for scores,ts in [(sc[[0,0,1,2,3,4]],th[mode]),(ps,pth[mode])]:
            for score,t in zip(scores,ts):
                b=base
                if b==1 and float(score)>t[0]:b=0
                if b==0 and base==0 and float(-score)>t[1]:b=1
                o.append(b)
        direct=g[1202+76*mode:1216+76*mode].reshape(7,2)
        c=np.ascontiguousarray([.70*direct+.30*qual[None,:],.65*direct+.35*probe[None,4:6],.65*direct+.20*qual[None,:]+.15*probe[None,4:6]+.10*np.array([ps[4],-ps[4]],'f4')[None,:]],'f4')
        aa.append(o);cc.append(c)
    return np.asarray(aa,'i4'),np.asarray(cc,'f4')
def row():
    return (rng.integers(-1,2,2,dtype='i4'),rng.normal(size=5).astype('f4'),rng.normal(size=2).astype('f4'),rng.normal(size=6).astype('f4'),rng.normal(size=5).astype('f4'),rng.normal(size=1360).astype('f4'),rng.normal(size=(2,6,2)),rng.normal(size=(2,5,2)))
def run():
    # Exact scalar arithmetic, signed zeros and thresholds at the score.
    rows=[row() for _ in range(2000)]
    for i,a in enumerate(rows):
        if i%10==0:
            a[6][:]=np.array([a[1][0],-a[1][0]],'f8')
            a[7][:]=np.array([a[4][0],-a[4][0]],'f8')
        if i%17==0:a[5][1202:1292]=np.copysign(np.float32(0),-1.)
    # Run the pure packet on an actual chronological trace later; synthetic
    # checks stress values and type boundaries, not trading performance.
    t=time.perf_counter();refs=[old(*a) for a in rows];ta=time.perf_counter()-t
    t=time.perf_counter();out=[packet(*a) for a in rows];tb=time.perf_counter()-t
    for i,(x,y) in enumerate(zip(refs,out)):
        assert all(a.tobytes()==b.tobytes() for a,b in zip(x,y)),i
    print(json.dumps(dict(checks=len(rows),reference_s=ta,candidate_s=tb,exact=True),indent=2))
if __name__=='__main__':run()
