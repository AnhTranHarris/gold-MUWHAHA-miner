"""Zero full-history concatenation for the original V5 local callback.

The native prior rows are read-only for the duration of the synchronous
callback. Preserve byte-verified chronological raw, sequence and meta
prefix, all original four local predictions/group per row, and the
original maturity-aware online update. Discard only redundant computed
static packet copies, not evidence, labels, models or adaptive state.
"""
from collections import OrderedDict,Counter
import ctypes as C
import hashlib,inspect
import os
from pathlib import Path
import numpy as np
from maturity_online import Prefix

class CompactLocal:
    def __init__(self,owner,online):
        self.owner=owner;self.online=online;self.prefix=Prefix()
        self.cap=0;self.n=0;self.recent=OrderedDict();self.stats=Counter()
        lib=C.CDLL(str(Path(__file__).resolve().parent.parent/'speed7'/'changed_rows.so'))
        self.detect=lib.tl_changed_runs
        self.detect.argtypes=(C.c_void_p,C.c_void_p,C.c_size_t,C.c_size_t,C.c_size_t,C.c_void_p,C.c_size_t)
        self.detect.restype=C.c_int64;self.runs=np.empty((256,2),'i8')
    def allocate(self,n):
        if n<=self.cap:return
        cap=max(n,256,2*self.cap)
        for name,width,dtype in [('p',4,'f8'),('g',None,'i8'),('t',None,'i8'),('dt',None,'i8'),('labels',12,'i4')]:
            a=np.empty((cap,) if width is None else (cap,width),dtype)
            if self.cap and name!='labels':a[:self.prefix.n]=getattr(self,name)[:self.prefix.n]
            setattr(self,name,a)
        self.cap=cap
    def row(self,r,s,m,y):
        # Key is the source's exact existing cache key, not a new market model.
        key=(int(m[0,0]),r[0].tobytes(),s[0].tobytes())
        z=self.recent.get(key)
        if z is None:
            z=self.owner.calculate(r,s,m,y,np.zeros((1,2),bool))[0].copy()
            self.recent[key]=z;self.stats['frozen_evaluations']+=1
            # This is only a deterministic result cache. All original evidence
            # is retained; evicted outputs are exactly re-evaluated on demand.
            if len(self.recent)>16:self.recent.popitem(last=False)
        else:self.recent.move_to_end(key)
        return z
    def changes(self,prior,c):
        # Every immutable changed row is re-evaluated, but a revision of just
        # one source row must not force re-inference of all other frozen rows.
        common=min(c,self.prefix.n);ranges=[]
        if common:
            for a,b in zip(prior,self.prefix.buffers):
                if not a.flags.c_contiguous:raise ValueError('Expected native packed rows')
                rowbytes=a.dtype.itemsize*a.shape[1]
                k=self.detect(b.ctypes.data,a.ctypes.data,common,rowbytes,a.strides[0],self.runs.ctypes.data,len(self.runs))
                if k<0:
                    ranges=[(0,c)];break
                ranges.extend((int(i),int(j)) for i,j in self.runs[:k])
        if c>common:ranges.append((common,c))
        merged=[]
        for i,j in sorted(ranges):
            if merged and i<=merged[-1][1]:merged[-1]=(merged[-1][0],max(merged[-1][1],j))
            else:merged.append((i,j))
        self.stats['changed_committed_rows']+=sum(max(0,min(j,common)-i) for i,j in merged)
        if c<self.n:self.stats['rollbacks']+=1
        if c>self.prefix.n:self.prefix.append(prior,c)
        for i,j in merged:
            for a,b in zip(prior,self.prefix.buffers):b[i:j]=a[i:j]
        return merged
    def __call__(self,raw,seq,meta,labels,raw_last,seq_last,meta_last):
        c=len(raw);n=c+1
        assert raw.shape==(c,30) and seq.shape==(c,210) and meta.shape==(c,3) and labels.shape==(c,12)
        assert raw_last.shape==(1,30) and seq_last.shape==(1,210) and meta_last.shape==(1,3)
        # No vstack of the historical 30/210-column arrays. Prefix retains
        # exact native rows to detect revisions and preserve causal evidence.
        prior=(raw,seq,meta)
        self.allocate(n)
        ranges=self.changes(prior,c)
        # Labels may become known after the row is committed. Always read
        # current native labels, rather than freezing them with feature rows.
        self.labels[:c]=labels;self.labels[c]=0
        y=self.labels[:n,:10].reshape(n,2,5)
        for lo,hi in ranges:
            for i in range(lo,hi):
                z=self.row(raw[i:i+1],seq[i:i+1],meta[i:i+1],y[i:i+1])
                self.g[i]=int(z[106]);self.p[i]=z[111:115]
            self.t[lo:hi]=meta[lo:hi,1];self.dt[lo:hi]=meta[lo:hi,0]
        self.n=c
        last=self.row(raw_last,seq_last,meta_last,y[c:n])
        # On rollback the retained suffix remains an exact deterministic cache.
        # The speculative row may differ from that suffix; restore its static
        # projections after the current-query calculation, without committing it.
        saved=(self.g[c],self.p[c].copy(),self.t[c],self.dt[c]) if c<self.prefix.n else None
        self.g[c]=int(last[106]);self.p[c]=last[111:115]
        self.t[c]=meta_last[0,1];self.dt[c]=meta_last[0,0]
        try:
            valid=self.labels[:n,11].astype(bool)&(self.t[:n]-self.dt[:n]<=2000)
            p2=self.online(self.p[:n],self.t[:n],self.dt[:n],valid,self.owner.targets(y),self.g[:n])
        finally:
            if saved is not None:self.g[c],self.p[c],self.t[c],self.dt[c]=saved
        # Exact source cooperative current row; retain every original 129 field.
        out=last.copy();out[115:119]=p2[-1]
        d2=.65*(p2[-1,2]-p2[-1,0])+.35*(p2[-1,3]-p2[-1,1])
        r=raw_last
        b=self.owner.basis(dict(ps=r[:,:5],base=r[:,5],opp=r[:,6:8],diff=r[:,8:21],context=r[:,21:29]))
        prob=self.owner.au['fit']['Static_fusion'].predict_proba(np.clip(self.owner.au['scaler'].transform(b),-6,6))[0,1]
        out[122]=d2>0;out[123]=(d2+.35*(prob-.5))>0
        self.stats['calls']+=1;self.stats['avoided_concat_bytes']+=c*(30*8+210*8+3*8)
        return out

def install(ns):
    from maturity_online import MaturityOnline
    owner=ns['lc'];old=owner.prefix_cached
    p=Path(inspect.getfile(type(owner)))
    if hashlib.sha256(p.read_bytes()).hexdigest()!='b2e68e7c45c20e5e388c747eabdfd2e47acc1fbd9ff85254440b211985168c01':
        raise RuntimeError('Unqualified original local authority source')

    if not isinstance(old.online,MaturityOnline):raise RuntimeError('Speed8 requires the Speed7 local online candidate')
    compact=CompactLocal(owner,old.online)
    reference_cache={}
    parity=os.getenv('TL_SPEED8_PARITY')=='1'
    if parity:
        # Independent learner state for the original Speed3 transport oracle.
        ref_online=MaturityOnline(old.online.old,'local',old.online.step,last_only=True)
        old.online=ref_online
    @ns['LCB']
    def cb(dt,d,raw,seq,n,m,r,s,y,out):
        try:
            arr=ns['arr'];x=arr(raw,'f8',30).reshape(1,30);z=arr(seq,'f8',210).reshape(1,210)
            meta=arr(m,'i8',n*3).reshape(n,3) if n else np.empty((0,3),'i8')
            pr=arr(r,'f8',n*30).reshape(n,30) if n else np.empty((0,30),'f8')
            ps=arr(s,'f8',n*210).reshape(n,210) if n else np.empty((0,210),'f8')
            yy=arr(y,'i4',n*12).reshape(n,12) if n else np.empty((0,12),'i4')
            ml=np.array([[dt,dt,d+1]],'i8')
            got=compact(pr,ps,meta,yy,x,z,ml)
            if parity:
                ll=np.vstack((yy,np.zeros((1,12),'i4')))
                ref=old(np.vstack((pr,x)),np.vstack((ps,z)),np.vstack((meta,ml)),ll[:,:10].reshape(-1,2,5),ll[:,10:].astype(bool),reference_cache)
                np.testing.assert_array_equal(got,ref)
            arr(out,'f8',129)[:]=got;return 1
        except BaseException:
            import traceback
            ns['errors'].append(traceback.format_exc());return 0
    ns['lc_cb']=cb
    return compact
