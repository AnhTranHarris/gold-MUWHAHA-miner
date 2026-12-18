"""Source-state transition/fallback qualification; no account state or training."""
import os,sys,json,itertools
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
os.environ['TL_PACKET_TRANSPORT']='direct'
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative';sys.path[:0]=[str(D.parent),str(W),str(D.parent/'speed9')]
import numpy as np
from v19_source import OriginalV19
from v20_source import OriginalV20
from native_packets import fast as F
a,b=OriginalV19(),OriginalV20();F.install_one(a,True);F.install_one(b,True)
f19=np.load(W/'v19_fixture_capture.npz');f20=np.load(W/'v20_fixture_capture.npz')
r19,r20=f19['stage'],f20['stage']
allp=list(itertools.product((-1,0,1),repeat=2))
orig_count=0
for m in (2,3,5,9):
    for i in range(9):
        origin=m*10000+i*10;dt=1767225600000+i*3001;key=(m,0,1);saved=a.delay.get(key)
        # Change the current month's existing delay table during the origin's
        # stage sequence, exactly as a real causal update could change it.
        for k in range(3):
            p=np.array(allp[(i+3*k)%9],'i4')
            j=(i*17+k*5)%len(r19[0]);args=(m,origin,origin+k+(i%2)*k*12,k,dt,dt+k*(400 if i%2 else 1200),dt+k*1400+100,i%4,1,p)
            if m>=3 and k==1:a.delay.pop(key,None)
            if m>=3 and k==2:a.delay[key]=np.array([0.,1.25],'f8')
            x=r19[k,j]['x'].copy();y=r20[k,j]['x'].copy()
            if i==0 and k==0:
                x=r19[k,j]['x'].copy();y=r20[k,j]['x'].copy()
                # noncontiguous but exactly same values; original source handles it.
                x=np.repeat(x,2)[::2];y=np.repeat(y,2)[::2]
            dest_a=(np.empty(854,'f8'),np.empty(48,'i4'),np.empty(48,'f4'))
            dest_b=(np.empty(696,'f8'),np.empty(40,'i4'),np.empty(40,'f4'))
            F.frame_into(a,(*args,x),dest_a)
            F.frame_into(b,(*args,y,f20['reg'][j],f20['passage'][j] if k==0 else np.full(104,np.nan,'f4')),dest_b)
        if saved is not None:a.delay[key]=saved
        else:a.delay.pop(key,None)
        assert not a.origin and not b.wait and not hasattr(a,'_tl_packet_dest') and not hasattr(b,'_tl_packet_dest')
        orig_count+=1
r=F.receipt();assert r['calls']['v19/fallback']==4 and r['calls']['v20/fallback']==4
r.update(scope='Changing parent directions, delay presence and calibration, stage clock gaps and strided-layout original fallback. Frozen source fixtures only.',origins=orig_count)
(D/'edge_fixture.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
