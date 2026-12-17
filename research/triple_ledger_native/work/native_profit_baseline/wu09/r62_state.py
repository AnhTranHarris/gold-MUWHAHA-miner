"""Exact R62 stream, preserving full eligible history and received teacher cutoffs."""
import ctypes as C, heapq, os, sys
from pathlib import Path
import numpy as np
P=C.c_void_p; I=C.c_int; L=C.c_int64; F=C.c_float
lib=C.CDLL(str(Path(__file__).with_name("r62_kernel.so")))
for name,args,rest in [('r62_new',[],P),('r62_free',[P],None),('r62_append',[P,L,L,I,I,I,F,F,F,F],I),('r62_mature',[P,C.c_size_t,I,I,I],I)]:
    fn=getattr(lib,name);fn.argtypes=args;fn.restype=rest
class Stream:
    def __init__(self):
        self.ptr=lib.r62_new()
        if not self.ptr:raise MemoryError('R62 allocation')
        self.ids={};self.pending=[]
    def __del__(self):
        if getattr(self,'ptr',None):lib.r62_free(self.ptr)
    def add(self,d,dt,t,g,base,score,probs,th):
        while self.pending and self.pending[0][0]<=d:
            _,i,v,b,s=heapq.heappop(self.pending)
            if not lib.r62_mature(self.ptr,i,v,b,s):raise RuntimeError('R62 maturity')
        if d in self.ids:raise RuntimeError('R62 duplicate decision')
        result=lib.r62_append(self.ptr,dt,t,d+1,g,base,score,*probs,th)
        if result not in (0,1):raise RuntimeError('R62 chronological append')
        self.ids[d]=len(self.ids)
        return result
    def teach(self,d,teacher,y):
        if d in self.ids:heapq.heappush(self.pending,(teacher,self.ids[d],*map(int,y[:3])))
def install():
    from v12_source import OriginalV12
    old=OriginalV12.streaming;teach=OriginalV12.teach
    parity=os.getenv('TL_R62_PARITY')=='1'
    smoke=128
    def stream(self,m,mode,r,base):
        if not hasattr(self,'_r62_state'):self._r62_state={};self._r62_parent=set()
        key=(m,mode)
        if key in self._r62_parent:return old(self,m,mode,r,base)
        try:
            bank=self._r62_state.get(key)
            if bank is None:bank=Stream();self._r62_state[key]=bank
            sc,prob,_=self.fields(r['x'],mode);j,th=self.cal[mode,m]['R61_competing'][r['g'],base]
            result=bank.add(r['decision'],r['dt'],r['t'],r['g'],base,sc[int(j)],prob,th)
            if parity or len(bank.ids)<=smoke:
                expected=old(self,m,mode,r,base)
                if result!=expected:raise RuntimeError(f'R62 parity: {m,mode,r["decision"],result,expected}')
            return result
        except (RuntimeError,ValueError,IndexError) as error:
            if parity:raise
            # Nonstandard chronology or mismatch: preserve entire original
            # decision path; the original received rows were never discarded.
            self._r62_state.pop(key,None);self._r62_parent.add(key)
            print(f'R62 exact original fallback {key}: {error}',file=sys.stderr,flush=True)
            return old(self,m,mode,r,base)
    def target(self,m,g,dt,t,d,teacher,x,p,o,y):
        out=teach(self,m,g,dt,t,d,teacher,x,p,o,y)
        for mode in (0,1):
            bank=getattr(self,'_r62_state',{}).get((m,mode))
            if bank is not None:bank.teach(d,teacher,y)
        return out
    OriginalV12.streaming=stream;OriginalV12.teach=target
