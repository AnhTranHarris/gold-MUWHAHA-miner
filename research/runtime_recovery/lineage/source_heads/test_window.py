"""Randomized horizon/cutoff/direct-sum checks and pre-expiry legacy equivalence."""
import ctypes as C, sys
from pathlib import Path
import numpy as np
from window_reference import Reference
D=Path(__file__).resolve().parent;P=C.c_void_p;I=C.c_int;L=C.c_int64;ptr=lambda x:x.ctypes.data
w=C.CDLL(str(D/'v5_window.so'));old=C.CDLL(str(Path(sys.argv[1]).resolve()))
for f,args,ret in [('new',[],P),('free',[P],None),('observe',[P,I,L,L,I,P,P,I],I),('read',[P,I,L,I,P,P],I),('stat',[P,I,I],C.c_size_t)]:
    a=getattr(w,'v5_window_'+f);a.argtypes=args;a.restype=ret
old.evidence_add.argtypes=[I,I,P,P,I];old.evidence_add.restype=I
old.evidence_read.argtypes=[I,I,P,P];old.evidence_read.restype=I
rng=np.random.default_rng(519)
h=w.v5_window_new();assert h
refs=[Reference(0),Reference(1)]
now=1789000000000;start=now;last=now-50000;errs=[0.,0.];exact=[0,0]
for i in range(5000):
    now+=int(rng.integers(1000,5000))
    if i%1100==0 and i>0:now+=3600000
    t=max(last,now-32000-int(rng.integers(0,18000)));last=t
    for typ in (0,1):
        k=19 if typ==0 else 4;g=int(rng.integers(54 if typ==0 else 32));p=rng.random(k);y=np.array([rng.random()>.5],'f8') if typ==0 else rng.uniform(-1,1,k)
        valid=int(rng.random()>.1);assert w.v5_window_observe(h,typ,now,t,g,ptr(p),ptr(y),valid)
        refs[typ].add(now,t,g,p,y,valid);out=np.empty(1 if typ==0 else 4,'f8')
        q=int(rng.integers(54 if typ==0 else 32));assert w.v5_window_read(h,typ,now,q,ptr(p),ptr(out))
        ref=refs[typ].read(now,q,p);errs[typ]=max(errs[typ],float(np.max(np.abs(out-ref))));np.testing.assert_allclose(out,ref,atol=1e-11,rtol=1e-11)
        if now-start<3400000:
            assert old.evidence_add(typ,g,ptr(p),ptr(y),valid)
            a=np.empty_like(out);assert old.evidence_read(typ,q,ptr(p),ptr(a))
            np.testing.assert_array_equal(out,a);exact[typ]+=1
for typ,k in ((0,19),(1,4)):
    p=np.ones(k,'f8')*.3;out=np.empty(1 if typ==0 else 4,'f8');a=now+3600000
    assert w.v5_window_read(h,typ,a,0,ptr(p),ptr(out))
    np.testing.assert_allclose(out,[.3] if typ==0 else p,atol=1e-15,rtol=0)
    assert w.v5_window_stat(h,typ,0)==0
    y=np.ones(1 if typ==0 else 4,'f8')
    assert w.v5_window_observe(h,typ,a,now,0,ptr(p),ptr(y),1)
    assert w.v5_window_stat(h,typ,3)==1
    assert not w.v5_window_read(h,typ,a-1,0,ptr(p),ptr(out))
print({'decisions':10000,'legacy_exact_before_expiry':exact,'max_error':errs,'stats':[[w.v5_window_stat(h,t,k) for k in range(7)] for t in (0,1)]})
w.v5_window_free(h)
# One contribution remains until the exact fill-age boundary and not a
# millisecond longer. Stale/future evidence never changes a fresh decision.
h=w.v5_window_new();t=1789000000000
for typ,k in ((0,19),(1,4)):
    p=np.linspace(.1,.9,k,dtype='f8');y=np.ones(1 if typ==0 else k,'f8')
    assert w.v5_window_observe(h,typ,t+32000,t,0,ptr(p),ptr(y),1)
    out=np.empty(1 if typ==0 else k,'f8');baseline=[p.mean()] if typ==0 else p
    assert w.v5_window_read(h,typ,t+3599999,0,ptr(p),ptr(out))
    assert not np.allclose(out,baseline)
    assert w.v5_window_read(h,typ,t+3600000,0,ptr(p),ptr(out))
    np.testing.assert_allclose(out,baseline,atol=1e-15,rtol=0)
    assert w.v5_window_stat(h,typ,0)==0
    assert not w.v5_window_observe(h,typ,t+3600000,t+3600001,0,ptr(p),ptr(y),1)
    assert w.v5_window_observe(h,typ,t+3600000,t,0,ptr(p),ptr(y),1)
    assert w.v5_window_stat(h,typ,3)==1
    assert w.v5_window_read(h,typ,t+3600000,0,ptr(p),ptr(out))
    np.testing.assert_allclose(out,baseline,atol=1e-15,rtol=0)
w.v5_window_free(h)
print('PASS exact 3,600,000 ms cutoff, future rejection, no stale resurrection')
# One-quote transactional aggregate view: expiry and a newly received teacher
# at the newer quote must not leak into the preceding quote's entry frame.
for f,args,ret in [('begin',[P,I,L,L,L],I),('seal',[P,I,L,L],I),('preview',[P,I,L,L,I,P,P],I)]:
    a=getattr(w,'v5_window_'+f);a.argtypes=args;a.restype=ret
h=w.v5_window_new();t=1789000000000
for typ,k in ((0,19),(1,4)):
    p=np.linspace(.1,.9,k,dtype='f8');y=np.ones(1 if typ==0 else k,'f8')
    assert w.v5_window_begin(h,typ,10,t+32000,t+31999)==1
    assert w.v5_window_seal(h,typ,10,t+32000)
    assert w.v5_window_observe(h,typ,t+32000,t,0,ptr(p),ptr(y),1)
    a=np.empty(1 if typ==0 else k,'f8');b=np.empty_like(a);c=np.empty_like(a)
    assert w.v5_window_read(h,typ,t+32000,0,ptr(p),ptr(a))
    now=t+3600000;prev=now-1
    assert w.v5_window_begin(h,typ,300,now,prev)==1
    assert w.v5_window_seal(h,typ,300,now)
    y2=np.zeros_like(y)
    assert w.v5_window_observe(h,typ,now,now-32000,0,ptr(p),ptr(y2),1)
    assert w.v5_window_read(h,typ,now,0,ptr(p),ptr(b))
    assert w.v5_window_begin(h,typ,299,prev,prev-1)==2
    assert w.v5_window_preview(h,typ,299,prev,0,ptr(p),ptr(c))
    np.testing.assert_array_equal(c,a);assert not np.allclose(c,b)
    assert w.v5_window_read(h,typ,now,0,ptr(p),ptr(c));np.testing.assert_array_equal(c,b)
    assert w.v5_window_begin(h,typ,298,prev-1,prev-2)==0
w.v5_window_free(h)
print('PASS one-quote snapshot: expiry/new evidence isolated; no state rewind; reject earlier request')
