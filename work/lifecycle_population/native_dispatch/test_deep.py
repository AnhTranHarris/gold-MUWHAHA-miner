from pathlib import Path
import sys,itertools,json,time
import numpy as np
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent))
from native_dispatch import _deep as n
n.configure_stack(np.column_stack,True);n.configure_clip(np.clip)
rng=np.random.default_rng(1462);checks=0
def verify(a,b):
    assert type(a)==type(b) and a.shape==b.shape and a.dtype==b.dtype and a.tobytes()==b.tobytes()
for r,d,e in itertools.product((1,2,7,32),('f4','f8','i8','bool'),('f4','f8','i4','u8','bool')):
    a=(rng.normal(size=(r,10))*4).astype(d);b=np.arange(r,dtype=e) if e!='bool' else np.ones(r,'bool')
    for x in ((a,b), (a[:,::2], b),(a[:,::-1],b),(np.asfortranarray(a),b)):
        verify(n.column_stack(x),np.column_stack(x));checks+=1
for d in ('f4','f8'):
 for shape in ((1,), (2,17),(1,72),(5,4,10)):
    a=rng.normal(size=shape).astype(d);a.flat[0]=-0.
    for lo,hi in ((0.,1.),(-3,4),(-0.,0.),(-1.2,2.3),(-.000001,.000002),(0,0),(-4.,-0.),(-2,2),(2,-2)):
        verify(n.clip(a,lo,hi),np.clip(a,lo,hi));checks+=1
    for x in (a,np.asfortranarray(a),a[...,::2],a.copy()):
        o=np.empty_like(x);r=np.clip(x,-1,1);verify(n.clip(x,-1,1,out=o),r);checks+=1
    a.flat[0]=np.inf;verify(n.clip(a,-2,2),np.clip(a,-2,2));checks+=1
    a.flat[0]=np.nan;verify(n.clip(a,-2,2),np.clip(a,-2,2));checks+=1
stats=n.stats()
n.configure_stack(np.column_stack,False)
a=rng.normal(size=(1,72)).astype('f4')
times=[]
for spec in (np.clip,n.clip,n.clip,np.clip):
 t=time.perf_counter()
 for _ in range(100000):spec(a,-1.,1.)
 times.append(time.perf_counter()-t)
log=dict(comparisons=checks,native_stats=stats,clip_kernel_numpy_seconds=(times[0]+times[3])/2,clip_kernel_native_seconds=(times[1]+times[2])/2,clip_kernel_speedup=(times[0]+times[3])/(times[1]+times[2]))
print(json.dumps(log,indent=2));(D/'deep_fixture.json').write_text(json.dumps(log,indent=2)+'\n')
