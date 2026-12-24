"""Received-only two-minute source identity and discontinuity clock.

No archival fallback: if an expired identity is accessed, fail rather than
manufacturing a route. IDs remain absolute; only their live mapping expires.
"""
from bisect import bisect_left,bisect_right
from collections import deque
import numpy as np
TTL_MS=120000
QUOTE_LIMIT=1200
NORMAL_QUOTE_BENCHMARK=550

class AnchorWindow:
    def __init__(self):
        self.active={};self.order=deque();self.last_fill=-1;self.last_time=-1;self.peak=0;self.retired=0
    def publish(self,fill,ordinal,at):
        fill,ordinal,at=map(int,(fill,ordinal,at))
        if fill<=self.last_fill or at<self.last_time or ordinal<0:raise RuntimeError('nonchronological source anchor')
        self.expire(at,fill)
        self.active[fill]=2*ordinal;self.order.append((at,fill));self.last_fill=fill;self.last_time=at
        self.peak=max(self.peak,len(self.active))
    def expire(self,now,received=None):
        while self.order and (int(now)-self.order[0][0]>TTL_MS or (received is not None and received-self.order[0][1]>=QUOTE_LIMIT)):
            _,fill=self.order.popleft();del self.active[fill];self.retired+=1
    def __getitem__(self,key):
        fill,side=key
        if side not in (0,1):raise ValueError('invalid anchor side')
        return self.active[fill]+side
    def __len__(self):return len(self.active)

class GapClock:
    """Sparse received discontinuities; exact epoch, including at boundary.

    The preceding received frontier is the retirement anchor. The next chunk's
    sparse gap entries may be prepared in bulk, but an ordinal query observes
    only discontinuities at or before that ordinal, never a future gap.
    """
    def __init__(self):
        self.gaps=[];self.epoch=0;self.floor=0;self.frontier=1;self.peak=0;self.retired=0
    def advance(self,q,start,end):
        if start!=self.frontier or not start<=end<=len(q):raise RuntimeError('gap frontier')
        times=q['t'][start-1:end]
        self.gaps.extend((np.flatnonzero(np.diff(times)>2000)+start).tolist());self.frontier=end
        self.peak=max(self.peak,len(self.gaps))
    def __getitem__(self,i):
        i=int(i)
        if not self.floor<=i<self.frontier:raise IndexError('gap query outside received two-minute window')
        return self.epoch+bisect_right(self.gaps,i)
    def expire(self,q):
        cutoff=int(q['t'][self.frontier-1])-TTL_MS
        self.floor=max(self.frontier-QUOTE_LIMIT,bisect_left(q['t'],cutoff,lo=self.floor,hi=self.frontier))
        n=bisect_right(self.gaps,self.floor)
        if n:
            self.epoch+=n;self.retired+=n;del self.gaps[:n]
