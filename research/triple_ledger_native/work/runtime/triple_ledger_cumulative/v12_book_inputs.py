"""Separate strict native book learner inputs from original V12 probe targets.
No fits or order authority. Actual carries settlement only, never virtual labels.
Strict virtual paths start at fill+2, unlike original source probe at fill+1.
"""
import ctypes as C
from dataclasses import dataclass
import numpy as np
P=C.c_void_p; I=C.c_int; L=C.c_int64

def api(lib,name,args):
    f=getattr(lib,name);f.argtypes=args;f.restype=I;return f

def ptr(a):return a.ctypes.data

def ro(a):
    a=np.ascontiguousarray(a);return np.frombuffer(a.tobytes(),dtype=a.dtype).reshape(a.shape)

@dataclass(frozen=True)
class BookInput:
    evidence: np.ndarray
    basis: np.ndarray
    target: np.ndarray
    path_target: np.ndarray
    exclusive_target: np.ndarray
    paired_cash: np.ndarray
    parent: np.ndarray
    policy: np.ndarray
    source_targets: np.ndarray
    source_frame: np.ndarray
    context: np.ndarray

class BookInputs:
    def __init__(self,lib,h,q,v12,trade_ids):
        self.h=h;self.q=q;self.v12=v12;self.trade_ids=dict(trade_ids)
        self.native=api(lib,'hg_v5_parent_book',[P,I,I,I,I,L,P])
        self.lane=api(lib,'hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P])
        self.frame=api(lib,'hg_aovl_v12_lane',[P,I,I,I,I,I,L,P,P,P,P])
        self.source=api(lib,'hg_aovl_v12_lane_targets',[P,I,I,I,I,I,L,P])
    def evidence(self,trade,b,s,c):
        a=np.zeros(36,'i8')
        if not self.native(self.h,trade,b,s,0 if b==0 else 2,c,ptr(a)):return None
        if a[8]>=c or a[10]>=c or a[4]!=b or a[5]!=s:raise ValueError('native book identity/frontier')
        return a
    def _path(self,f,end,b):
        q=self.q;f=int(f);end=int(end);idx=np.arange(f+2,end,dtype='i8')
        if not len(idx) or q['t'][end]<=q['t'][f]+30000 or np.any(np.diff(q['t'][f:end+1])>2000):raise ValueError('invalid strict path')
        dt=q['t'][idx]-q['t'][f]
        cash=np.column_stack((q['b'][idx].astype('i8')-int(q['a'][f])-2,int(q['b'][f])-q['a'][idx].astype('i8')-2))
        val=cash if b==1 else -cash # native loss severity; evidence retains signed cash
        y=val.max(axis=0);lab=np.zeros((2,6),'i8');lab[:,:2]=30001;lab[:,3:5]=-100000
        duration=np.minimum(q['t'][idx+1]-q['t'][idx],30000-dt)
        for s in (0,1):
            a=val[:,s];p=int(np.argmax(a));pos=a>0;hi=a>20
            if pos.any():lab[s,0]=dt[np.flatnonzero(pos)[0]]
            if hi.any():lab[s,1]=dt[np.flatnonzero(hi)[0]]
            lab[s,2]=min(0,int(a[:p+1].min()))
            for k,h in ((3,5000),(4,15000)):
                if (dt<=h).any():lab[s,k]=a[dt<=h].max()
            lab[s,5]=duration[pos].sum()
        return y,lab
    def packet(self,trade,b,s,c,row,source_targets):
        e=self.evidence(trade,b,s,c)
        if e is None:return None
        x=row['x'];g=int(row['g']);basis=x[220+161*s:220+161*(s+1)].astype('f4')
        expected=self.v12.r['basis'](x[:160].astype('f4').reshape(1,2,80),x[160:220].astype('f4')[None,:],np.array([g],'i4'),s)[0]
        np.testing.assert_array_equal(basis,expected)
        cash=int(e[9]);path=np.empty(0,'f4');exclusive=np.empty(0,'f4');pair=np.empty(0,'i8')
        if b==0:
            # Original actual-head transform, applied to real settled cash.
            target=np.array([cash>0,np.arcsinh(cash/100.),cash>20],'f4')
        else:
            other=self.evidence(trade,b,1-s,c)
            if other is None:return None
            if int(other[8])!=int(e[8]):raise ValueError('unmatched virtual maturity')
            y,labels=self._path(e[1],e[8],b)
            pair=np.array([cash,int(other[9])],'i8') if s==0 else np.array([int(other[9]),cash],'i8')
            np.testing.assert_array_equal(y,pair if b==1 else -pair)
            target=self.v12.r['targ'](y[None,:],s)[0]
            path=self.v12.p['target'](y[None,:],labels[None,:,:],s)[0]
            if (y>0).sum()==1:exclusive=np.array([y[s]>0],'f4')
        return BookInput(*map(ro,(e,basis,target,path,exclusive,pair,row['parent'],row['out'],source_targets,row['x'],np.array([row['month'],row['g'],row['dt'],row['t'],row['decision'],row['teacher']],'i8'))))
    def read(self,r,rs,t,ts,i,c):
        m=np.zeros(14,'i8');hist=np.zeros(300,'f8');pa=np.zeros(24,'f8');r1=np.zeros(134,'f4');a=(self.h,r,rs,t,ts,i,c)
        if not self.lane(*a,ptr(m),ptr(hist),ptr(pa),ptr(r1)):return None
        meta=np.zeros(5,'i8');x=np.zeros(631,'f8');o=np.zeros(28,'i4');y=np.zeros(15,'i4');target=np.zeros(46,'f8')
        if not self.frame(*a,ptr(meta),ptr(x),ptr(o),ptr(y)) or not self.source(*a,ptr(target)):return None
        d=int(meta[0]);row=self.v12.rows[d]
        if int(m[2])!=d or int(meta[2])>=c or row['teacher']!=meta[2]:raise ValueError('unmatched source frontier')
        np.testing.assert_array_equal(x,row['x']);np.testing.assert_array_equal(o,row['out'])
        trade=self.trade_ids[int(m[0])]
        recipient=self.packet(trade,r,rs,c,row,target)
        teacher=self.packet(trade,t,ts,c,row,target) if t>=0 else None
        if recipient is None or (t>=0 and teacher is None):return None
        for packet in (recipient,teacher):
            if packet is not None and (packet.evidence[0]!=m[0] or packet.evidence[1]!=m[1]):raise ValueError('native trade identity mismatch')
        return recipient,teacher
