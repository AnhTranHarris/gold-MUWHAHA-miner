from pathlib import Path
import sys, itertools, json, time
import numpy as np
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent))
from native_dispatch import _dispatch as n
original=np.column_stack
n.configure_stack(original,True)
rng=np.random.default_rng(1245)
types=['bool','i1','u1','i2','u2','i4','u4','i8','u8','f4','f8']
count=0
for a,b,c in itertools.product(types,repeat=3):
    aa=np.array([[False,True,False]],dtype=a)
    bb=np.array([1],dtype=b)
    cc=np.array([[0,1,0,1]],dtype=c)
    x=(aa,bb,cc);r=original(x);q=n.column_stack(x)
    assert q.dtype==r.dtype and q.shape==r.shape and q.tobytes()==r.tobytes()
    count+=1
for d in ['f4','f8']:
    for x in [np.array([[-0.,0.,np.nan,np.inf,-np.inf]],dtype=d),rng.normal(size=(1,13)).astype(d)]:
        for y in [x,np.array([1],dtype='i8'),np.array([0],dtype='bool'),np.empty((1,0),dtype=d)]:
            assert n.column_stack([x,y]).tobytes()==original([x,y]).tobytes();count+=1
for x in ([np.ones(3),np.arange(3)],[np.ones((2,4)),np.ones((2,2))],[np.ones((1,4))[:,::2]],[[1,2],[3,4]],[np.array([1],dtype='>i4')], [np.array([1],dtype='O')]):
    q=n.column_stack(x);r=original(x);assert np.array_equal(q,r);count+=1
x=np.array([1]);assert n.column_stack(tup=(x,x)).tobytes()==original(tup=(x,x)).tobytes();count+=1
# Kernel-level diagnostic; both use same input and output, no parity instrumentation.
n.configure_stack(original,False)
cases=[tuple(np.ones((1,k),'f4') for k in (8,16,3,64,12,2,1)),(np.ones((1,16),'f4'),np.ones(1,'i4'),np.ones((1,4),'bool'))]
results=[]
for x in cases:
    t=[]
    for fun in (original,n.column_stack,n.column_stack,original):
        a=time.perf_counter()
        for _ in range(50000):fun(x)
        t.append(time.perf_counter()-a)
    results.append(dict(numpy_seconds=(t[0]+t[3])/2,native_seconds=(t[1]+t[2])/2,speedup=(t[0]+t[3])/(t[1]+t[2])))
r=dict(comparisons=count,native_stats=n.stats(),kernel_benchmark=results)
print(json.dumps(r,indent=2));(D/'stack_fixture.json').write_text(json.dumps(r,indent=2)+'\n')
