"""Exact causal R62 streaming on the authentic ordinary-runtime source domain."""
import ctypes as C
from collections import deque
import numpy as np
from v12_runtime_connection import V12Runtime
from r66_r68_connection import HistoricalV12
from v12_source import ROOT
P=C.c_void_p;I=C.c_int;L=C.c_int64;F=C.c_float

def load_stream():
    l=C.CDLL(str(ROOT/'v12_stream_core.so'))
    for n,args,rest in [('new',[],P),('free',[P],None),('observe',[P,L,I,I,P,P,I],None),('decide',[P,L,I,I,F,F],I)]:
        f=getattr(l,'v12_stream_'+n);f.argtypes=args;f.restype=rest
    return l

class Stream:
    def __init__(self):
        self.lib=load_stream();self.handle=self.lib.v12_stream_new();self.pending=deque();self.last=-1
    def close(self):
        if self.handle:self.lib.v12_stream_free(self.handle);self.handle=None
    def __del__(self):self.close()
    def step(self,dt,g,side,score,threshold,prob,row):
        if dt<self.last:raise ValueError('nonchronological R62 source')
        self.last=dt
        while self.pending and self.pending[0][0]['t']+32000<=dt:
            a,s,p=self.pending.popleft()
            # In the native clock the teacher is issued before the next decision
            # at or after maturity. Do not silently discard a delayed label.
            if a['label'] is None or a['teacher']>row['decision']:raise ValueError('R62 eligible teacher missing')
            y=np.ascontiguousarray(a['label'][1:3],dtype='i4')
            self.lib.v12_stream_observe(self.handle,dt,a['g'],s,p.ctypes.data,y.ctypes.data,int(a['label'][0]))
        out=self.lib.v12_stream_decide(self.handle,dt,g,side,score,threshold)
        self.pending.append((row,out,np.ascontiguousarray(prob,'f4')))
        return out

class IncrementalHistoricalV12(HistoricalV12):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.streams=[Stream(),Stream()]
    def streaming(self,m,mode,r,base):
        sc,pr,_=self.fields(r['x'],mode);tb=self.cal[mode,m]['R61_competing'][r['g'],base]
        return self.streams[mode].step(r['dt'],r['g'],base,sc[int(tb[0])],tb[1],pr,r)
