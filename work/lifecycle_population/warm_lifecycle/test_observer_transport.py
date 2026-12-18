"""Independent native call scheduling and address lifetime/offset QC."""
import os,sys,ctypes as C,time,statistics
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from warm_lifecycle.observer_schedule import LaneSchedule,STATS
from warm_lifecycle._native_pointer import address
P=C.c_void_p;I=C.c_int32;L=C.c_int64
COUNT=C.CFUNCTYPE(I,P,I,I,I,I)
READ=C.CFUNCTYPE(I,P,I,I,I,I,I,L,P,P,P,P)
def view(addr,ct,n):return np.ctypeslib.as_array((ct*n).from_address(addr))
keys=((0,0,-1,-1),(1,1,0,0),(2,0,1,0))
class Fake:
    @COUNT
    def count(h,a,b,c,d):return [0,3,8][a]
    @READ
    def lane(h,a,b,c,d,i,cut,m,hist,path,r1):
        if (i+cut)%3==0:return 0
        view(m,L,14)[:]=a*1000+i*20+np.arange(14)
        view(hist,C.c_double,300)[:]=i*.5+np.arange(300)
        view(path,C.c_double,24)[:]=cut+np.arange(24)
        view(r1,C.c_float,134)[:]=-i+np.arange(134)
        return 1
os.environ['TL_OBSERVER_SCHEDULE_VERIFY']='1'
c=Fake();schedule=LaneSchedule(keys,c)
for cut in range(1,100):
    groups=list((k,list(rows)) for k,rows in schedule.rows(c,1,cut))
    assert [k for k,rows in groups]==list(keys)
    for k,rows in groups:
        assert [i for i,*_ in rows]==[i for i in range(c.count(1,*k)) if (i+cut)%3]
assert STATS['direct_exact_rows']==STATS['successful_reads']
print('Lane schedule direct exact fixture:',dict(STATS))
# Addresses must agree with original, including negative strides, empty,
# read-only, multidimensional, dtype/stride/view and subclass behavior.
x=np.arange(1024,dtype='f8').reshape(32,32)
class Child(np.ndarray):pass
samples=[x,x.T,x[::-1],x[1:,2::2],x[:0],x[0,1:],x.astype('f4'),x.astype('i8'),x.view(Child),np.zeros((),dtype='i8')]
samples[4].flags.writeable=False
for a in samples:assert address(a)==a.ctypes.data
try:address(object())
except AttributeError:pass
else:raise AssertionError('original attribute failure not preserved')
def bench(fn):
    start=time.perf_counter_ns()
    for i in range(100000):
        fn(samples[i%len(samples)])
    return (time.perf_counter_ns()-start)/100000
base=lambda a:a.ctypes.data
b=[];n=[]
for i in range(5):
    if i%2:n.append(bench(address));b.append(bench(base))
    else:b.append(bench(base));n.append(bench(address))
print('Address microbenchmark, median ns per call, original/native:',statistics.median(b),statistics.median(n))
