"""Differential of shared V13 teacher identities against 22 independent finite routers."""
import ctypes as C
import heapq
import json
from pathlib import Path
import numpy as np
P=C.c_void_p;I=C.c_int;L=C.c_int64
D=Path(__file__).resolve().parent
def bind(lib,defs):
    for name,args,restype in defs:
        f=getattr(lib,name); f.argtypes=args;f.restype=restype
    return lib
native=bind(C.CDLL(str(D/'v13_finite.so')),[
    ('v13_router_new',[I],P),('v13_router_free',[P],None),
    ('v13_router_step',[P,L,L,I,I,I,P,P,P,P,I],I),
    ('v13_router_mature',[P,I,I,I,I],I),
    ('v13_router_stat',[P,I],C.c_size_t),
    ('v13_finite_batch_new',[],P),('v13_finite_batch_free',[P],None),
    ('v13_finite_batch_step',[P,L,L,I,I,I,P,P,P,P,P],I),
    ('v13_finite_batch_mature',[P,I,I,I,I],I),
    ('v13_finite_batch_stat',[P,I],C.c_size_t)])
transport=bind(C.CDLL(str(D.parent/'upstream_redesign/v13_batch.so')),[
    ('v13_batch_step',[P,P,L,L,I,I,I,P,P,P,P,P],I),
    ('v13_batch_mature',[P,P,I,I,I,I],I)])
ptr=lambda x:x.ctypes.data
handles=(P*22)(*(native.v13_router_new(i%11==5) for i in range(22)))
h=native.v13_finite_batch_new()
assert h and all(handles)
step=C.cast(native.v13_router_step,P); mature=C.cast(native.v13_router_mature,P)
rng=np.random.default_rng(13062)
now=1789000000000
labels=[]
out=np.empty(22,dtype='i4'); ref=np.empty_like(out)
N=10000; nteachers=0; late=0
try:
    for f in range(1,N+1):
        now+=int(rng.integers(1000,16000))
        if f%1500==0:now+=3600000
        while labels and labels[0][0]<=now:
            _,id,v,y0,y1=heapq.heappop(labels)
            assert native.v13_finite_batch_mature(h,id,v,y0,y1)==1
            assert transport.v13_batch_mature(mature,handles,id,v,y0,y1)==1
            assert native.v13_finite_batch_mature(h,id,v,y0,y1)==0
            nteachers+=1
        t=now+int(rng.integers(0,1200))
        # monotone t because decision steps may be only 1 second apart.
        t=max(t,locals().get('last_t',-1)); last_t=t
        pop=int(rng.integers(0,3));mask=int(rng.integers(0,64))
        x=rng.normal(.05,.25,264).astype('f4');p=rng.integers(-1,2,2,dtype='i4')
        th=rng.uniform(0,.3,32);ft=rng.uniform(-.05,.3,36)
        assert native.v13_finite_batch_step(h,now,t,f,pop,mask,ptr(x),ptr(p),ptr(th),ptr(ft),ptr(out))==1
        assert transport.v13_batch_step(step,handles,now,t,f,pop,mask,ptr(x),ptr(p),ptr(th),ptr(ft),ptr(ref))==1
        np.testing.assert_array_equal(out,ref)
        due=t+32000+int(rng.integers(-18000,83000))
        heapq.heappush(labels,(due,f,int(rng.random()>.15),int(rng.integers(-250,251)),int(rng.integers(-250,251))))
    stats=[native.v13_finite_batch_stat(h,k) for k in range(14)]
    for k in range(3,9):
        if k==4:continue # Sum of independent peak measurements, not simultaneously observed.
        assert stats[k]==sum(native.v13_router_stat(handles[i],k) for i in (5,16))
    assert stats[10]==sum(native.v13_router_stat(handles[i],10) for i in (5,16))
    assert stats[10]>0 and stats[5]>0 and stats[11]==len(labels)
    assert stats[12]==nteachers and stats[13]==19*N
    print(json.dumps(dict(offers=N,policy_outputs=N*22,teacher_events=nteachers,duplicate_teacher_rejections=nteachers,late_adaptive_labels=stats[10],expired_adaptive_impulses=stats[5],duplicate_identity_inserts_eliminated=stats[13],result='PASS')))
finally:
    native.v13_finite_batch_free(h)
    for s in handles:native.v13_router_free(s)
