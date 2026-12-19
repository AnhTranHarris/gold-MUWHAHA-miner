"""Compact disk-only causal offer projections for the HFT08 research comparator."""
import os
from pathlib import Path
import struct
import numpy as np
ROW=struct.Struct('<qb12f')
class GuardTraceSpool:
    def __init__(self,path):
        self.path=Path(path);self.f=self.path.open('w+b');self.count=0;self.last=-1
    def publish(self,fill,z):
        if fill<=self.last:raise ValueError('nonmonotonic guard trace')
        s=int(z['side'][0]);a=z['actual'][0,s];v=z['virtual'][0,s];m=z['margin'][0]
        t=np.zeros(12,'f4');t[:3]=not bool(z['fallback'][0]),int(z['capacity'][0])/6.,int(z['parent'][0])==s
        if not bool(z['fallback'][0]):
            t[3:5]=np.tanh(m[[s,1-s]]);t[5:8]=np.tanh(a[0:1]/3)[0],a[1],v
        t=np.nan_to_num(t,nan=0,posinf=1,neginf=-1)
        self.f.seek(0,os.SEEK_END);self.f.write(ROW.pack(fill,s,*t));self.count+=1;self.last=fill
    def read(self,fill,side,frontier):
        if not 0<=fill<frontier:return None
        self.f.flush();lo=0;hi=self.count
        while lo<hi:
            m=(lo+hi)//2;self.f.seek(m*ROW.size);row=ROW.unpack(self.f.read(ROW.size))
            if row[0]<fill:lo=m+1
            else:hi=m
        if lo>=self.count:return None
        self.f.seek(lo*ROW.size);row=ROW.unpack(self.f.read(ROW.size))
        if row[:2]!=(fill,side):return None
        return np.asarray(row[2:],'f4')[None,:]
    def receipt(self):
        self.f.flush();return dict(records=self.count,bytes=self.count*ROW.size,operational=False,authority=False)
