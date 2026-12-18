"""Synchronous frontier-scoped transport. Retain the independent original reads,
recipient order, exact bytes, maturity checks and transaction/retirement sequence.
No quote/state ownership, no source policy changes and no reuse across frontiers.
"""
import ctypes as C
import os
from collections import Counter
from pathlib import Path
import numpy as np

P=C.c_void_p;I=C.c_int32;L=C.c_int64
STATS=Counter()
def ptr(a):return a.ctypes.data
class LaneSchedule:
    def __init__(self,keys,c):
        self.keys=tuple(keys);self.key_array=np.asarray(self.keys,dtype='i4')
        assert self.key_array.shape == (len(self.keys),4)
        self.counts=np.empty(len(self.keys),'i4')
        self.offsets=np.empty(len(self.keys)+1,'i4')
        self.native=C.CDLL(str(Path(__file__).with_name('_observer_schedule.so')))
        self.count=self.native.tl_lane_counts;self.count.argtypes=[P,P,P,I,P];self.count.restype=L
        self.read=self.native.tl_lane_reads;self.read.argtypes=[P,P,P,I,P,L,L,P,P,P,P,P,P];self.read.restype=L
        self.count_fn=C.cast(c.count,P);self.read_fn=C.cast(c.lane,P)
        self.capacity=-1
    def rows(self,c,h,cut):
        nkeys=len(self.keys)
        count=self.count(h,self.count_fn,ptr(self.key_array),nkeys,ptr(self.counts))
        if not 0<=count<=np.iinfo(np.int32).max:raise RuntimeError(('invalid lane count',cut,count))
        # Exact size at live frontier, never cumulative; drop previous buffers.
        if count!=self.capacity:
            self.capacity=count
            self.lanes=np.empty(count,'i4')
            self.m=np.empty((count,14),'i8')
            self.hist=np.empty((count,300),'f8')
            self.path=np.empty((count,24),'f8')
            self.r1=np.empty((count,134),'f4')
            STATS['frontier_buffer_allocations']+=1
        n=self.read(h,self.read_fn,ptr(self.key_array),nkeys,ptr(self.counts),cut,count,ptr(self.offsets),ptr(self.lanes),ptr(self.m),ptr(self.hist),ptr(self.path),ptr(self.r1))
        if not 0<=n<=count:raise RuntimeError(('invalid lane read count',cut,n,count))
        STATS.update(frontiers=1,original_counts=nkeys,original_reads=count,successful_reads=n,python_crossings_avoided=nkeys+count-2)
        STATS['peak_live_lane_rows']=max(STATS['peak_live_lane_rows'],count)
        # Direct independent original readback at the same frontier, no policy invocation.
        if os.getenv('TL_OBSERVER_SCHEDULE_VERIFY')=='1':
            outputs=[np.empty(w,d) for w,d in ((14,'i8'),(300,'f8'),(24,'f8'),(134,'f4'))]
            for k,key in enumerate(self.keys):
                assert c.count(h,*key)==self.counts[k]
                j=int(self.offsets[k])
                for lane in range(self.counts[k]):
                    if not c.lane(h,*key,lane,cut,*map(ptr,outputs)):continue
                    assert j<int(self.offsets[k+1]) and self.lanes[j]==lane
                    for a,b in zip(outputs,(self.m[j],self.hist[j],self.path[j],self.r1[j])):
                        assert a.tobytes()==b.tobytes(),(cut,key,lane)
                    j+=1
                    STATS['direct_exact_rows']+=1
                assert j==self.offsets[k+1]
        for k,key in enumerate(self.keys):
            lo,hi=map(int,self.offsets[k:k+2])
            # Iteration is synchronous and rows are borrowed only until capture
            # finishes; the existing ro() copies retained evidence.
            yield key,((int(self.lanes[j]),self.m[j],self.hist[j],self.path[j],self.r1[j]) for j in range(lo,hi))
def collect(owner,c,h,cut,keys):
    if not hasattr(owner,'_lane_schedule'):owner._lane_schedule=LaneSchedule(keys,c)
    return owner._lane_schedule.rows(c,h,cut)
