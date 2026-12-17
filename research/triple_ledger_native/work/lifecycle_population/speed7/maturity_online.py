"""Exact causal V5 state reuse; original online arithmetic is unchanged.

Immutable-prefix validation includes p, t, dt and group. Mutable outcome
fields are validated through the *consumed* index of the source state,
not through the last query. A pending outcome cannot have affected state.
The current row and its matured updates remain speculative.
"""
import ctypes as C
import os
from collections import Counter
import numpy as np

try:
    _memcmp=C.CDLL(None).memcmp
    _memcmp.argtypes=(C.c_void_p,C.c_void_p,C.c_size_t)
    _memcmp.restype=C.c_int
except (AttributeError,OSError):
    _memcmp=None

class Prefix:
    def __init__(self):
        self.n=0;self.cap=0;self.buffers=None
    def matches(self,arrays):
        if not self.n:return True
        if len(arrays)!=len(self.buffers):return False
        for a,b in zip(arrays,self.buffers):
            if len(a)<self.n or a.dtype!=b.dtype or a.shape[1:]!=b.shape[1:]:return False
            aa=a[:self.n];bb=b[:self.n]
            if _memcmp is not None and aa.flags.c_contiguous:
                if _memcmp(aa.ctypes.data,bb.ctypes.data,aa.nbytes):return False
            elif not np.array_equal(aa.view('u1'),bb.view('u1')):return False
        return True
    def append(self,arrays,n):
        if n<self.n:raise RuntimeError('Prefix regression')
        if n>self.cap:
            cap=max(n,256,self.cap*2)
            buf=[np.empty((cap,)+a.shape[1:],a.dtype) for a in arrays]
            if self.buffers is not None:
                for a,b in zip(buf,self.buffers):a[:self.n]=b[:self.n]
            self.cap=cap;self.buffers=buf
        if n>self.n:
            for a,b in zip(arrays,self.buffers):b[self.n:n]=a[self.n:n]
            self.n=n

class MaturityOnline:
    def __init__(self,old,kind,step,last_only=False):
        if kind not in ('global','local'):raise ValueError(kind)
        self.old=old;self.kind=kind;self.step=step;self.last_only=last_only
        self.stats=Counter();self.reset()
    def reset(self):
        self.static=Prefix();self.labels=Prefix();self.n=0;self.cap=0
        self.results=None;self.state=None
    def initial(self,a):
        if self.kind=='global':
            k=a[0].shape[1]
            return (np.zeros((54,k)),np.zeros(54),np.zeros(k),0.,0)
        return (np.zeros((32,4)),np.zeros(32),0)
    def __call__(self,*args):
        a=tuple(np.ascontiguousarray(x) for x in args)
        n=len(a[0]);c=n-1
        if n<1 or any(len(x)!=n for x in a):raise ValueError('Invalid online rows')
        # Layout from the two pinned source functions: p,t,dt,[labels],group.
        # Valid/ex/truth participate only in the release while loop.
        static=(*a[:3],a[-1]);labels=a[3:-1]
        if c<self.n or not self.static.matches(static) or not self.labels.matches(labels):
            self.stats['rebuilds']+=1;self.reset()
        if self.state is None:self.state=self.initial(a)
        if n>self.cap:
            # Preserve exactly the full output when requested; last-only uses
            # the same original step and a reusable output buffer.
            cap=max(n,256,2*self.cap)
            buf=np.empty((cap,)+(() if self.kind=='global' else (4,)),'f8')
            if self.results is not None:buf[:self.n]=self.results[:self.n]
            self.results=buf;self.cap=cap
        if c>self.n:
            self.state=self.step(*a,*self.state,self.n,c,self.results)
            j=int(self.state[-1])
            assert self.labels.n<=j<=c
            self.static.append(static,c);self.labels.append(labels,j)
            self.stats['committed_queries']+=c-self.n;self.n=c
        # Do not commit the last hypothetical row or the release it triggers.
        scratch=tuple(x.copy() if isinstance(x,np.ndarray) else x for x in self.state)
        self.step(*a,*scratch,c,n,self.results)
        self.stats['calls']+=1
        out=self.results[c:n].copy() if self.last_only else self.results[:n].copy()
        if os.getenv('TL_SPEED7_PARITY')=='1':
            ref=self.old(*args)
            np.testing.assert_array_equal(out,ref[-1:] if self.last_only else ref)
        return out

def install(ns,install_v5_prefix):
    # Installed only after speed3 LocalLast; before compiling speed6 score.
    # Reuse precisely the original AST-extracted, Numba-compiled step functions.
    from pathlib import Path
    import hashlib
    import v5_accel
    from v5_accel import Online,global_step,local_step
    from target_cache import TargetCache
    root=Path(ns['v5'].root)
    pins={Path(v5_accel.__file__):'4cb4009cf8b5d3ce253e71097d068ffcfba673de8c6bcbf2b52be6f5fec862d8',
          root/'research.py':'443232949a8c29e5af188e386905b84e2149e88e7d3538c6dfda65136dc9cf7f',
          root/'local_authority.py':'fd3b76ca24085bd71f1d93e6385a07c55251fd029809cc206278a972f658d199'}
    for path,digest in pins.items():
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise RuntimeError(f'Unqualified V5 online source: {path}')
    g=ns['v5'].score.__globals__
    owner=ns['lc'];local=owner.prefix_cached
    glob=g['online'];loc=local.online
    if not isinstance(glob,Online) or not isinstance(loc,Online):
        raise RuntimeError('Expected original incremental V5 online instances')
    ga=MaturityOnline(glob.old,'global',global_step,last_only=True)
    la=MaturityOnline(loc.old,'local',local_step,last_only=True)
    target=TargetCache(owner.targets)
    # Only the speed6 last-row authority receives the last-only global
    # online function. Restore the original full-output online entrypoint
    # so ordinary original inference/parity consumers are never collapsed.
    g['online']=ga
    try:
        install_v5_prefix(ns)
    finally:
        g['online']=glob
    owner.targets=target;local.online=la
    return ga,la,target
