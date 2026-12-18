"""Current owner exact transport, V5 feature reuse, V7 frozen distance reuse."""
import inspect,os
from pathlib import Path
from collections import Counter
import numpy as np
from native_source_packets.fast import pin,check
from . import _native as native
STATS=Counter()
PARITY=os.getenv('TL_V5V7_PARITY')=='1'
def install_views(ns):
    import r132_native_connection as r132
    old=ns['arr'];oldview=r132.view
    pin(inspect.getfile(old),'cdf01e64839fe9358aa3e36e8e3ffbb35620205529599b762ca1bc5c005a7167')
    pin(inspect.getfile(oldview),'0015c461ebcd5b97879a19749c225f67e5f203914e06ac08aa6a5795902c25c4')
    native.configure(old,oldview)
    # Synchronous borrowed native receiver pointers in both original callbacks.
    ns['arr']=native.arr
    r132.view=native.view
def install_v5(owner):
    ref=owner.authority_last
    pin(inspect.getfile(ref),'4744d988ffba73ff741ba98c2442025a839a03877a67b41e3049db109791f58c')
    pin(owner.root/'research.py','443232949a8c29e5af188e386905b84e2149e88e7d3538c6dfda65136dc9cf7f')
    # Use original prefix owner and compiled score/online functions. Never
    # create a second adaptive state or perform learning on a speculative row.
    scope=inspect.getclosurevars(ref).nonlocals
    score=scope['score'];cache=score.__globals__['cache']
    from speed6.v5_prefix import same
    if cache.tail:raise RuntimeError('Experimental tail mode not qualified')
    coefficients=np.array([e.coef_[0,0] for e in owner.au['experts']])
    intercepts=np.array([e.intercept_[0] for e in owner.au['experts']])
    scaler=owner.au['scaler'];ctx=owner.au['ctxscale']
    volcuts=owner.au['volcuts'];trendcut=owner.au['trendcut']
    assert coefficients.shape==intercepts.shape==(19,)
    def shared(aa):
        z=owner.basis(aa)
        pr=1/(1+np.exp(-np.clip(z*coefficients+intercepts,-40,40)))
        vol=np.digitize(aa['context'][:,0],volcuts)
        tr=np.where(aa['context'][:,1]<-trendcut,0,np.where(aa['context'][:,1]>trendcut,2,1))
        g=(aa['hour']//4)*9+vol*3+tr
        f0=np.clip(scaler.transform(z),-6,6)
        c=np.clip(ctx.transform(aa['context']),-5,5)
        f1=np.column_stack([f0,c,(f0[:,:,None]*c[:,None,:4]).reshape(len(f0),-1)])
        if PARITY:
            refs=cache.derive(aa)
            for a,b,n in zip((z,pr,g),refs,('basis','experts','group')):check(a,b,'V5 '+n)
            check(f0,cache.features(aa,False),'V5 static inputs')
            check(f1,cache.features(aa,True),'V5 contextual inputs')
            STATS['v5_shared_parity']+=len(z)
        return z,pr,g,f0,f1
    def static(raw,a):
        if raw.dtype!=np.float64 or raw.ndim!=2 or raw.shape[1]!=30 or not len(raw):
            raise ValueError('V5 prefix requires original float64 raw rows')
        # Same original prefix witness, speculative final row, allocation,
        # invalidation and full-shape BLAS paths; only duplicated work removed.
        n=len(raw);c=n-1
        if c<cache.n or (cache.n and not same(raw[:cache.n],cache.raw[:cache.n])):
            cache.n=0;cache.rebuilds+=1
        cache.allocate(n);i=cache.n
        aa={k:v[i:n] for k,v in a.items()}
        z,pr,g,f0,f1=shared(aa)
        cache.raw[i:n]=raw[i:n];cache.pr[i:n]=pr;cache.group[i:n]=g
        cache.f0[i:n]=f0;cache.f1[i:n]=f1
        cache.n=c;cache.new_rows+=n-i
        p0=cache.fit[cache.names[0]].predict_proba(cache.f0[:n])[-1:]
        p1=cache.fit[cache.names[1]].predict_proba(cache.f1[:n])[-1:]
        STATS['v5_shared_rows']+=n-i;STATS['v5_shared_calls']+=1
        return z[-1:],cache.pr[:n],cache.group[:n],p0[:,1],p1[:,1]
    cache.static=static
    th=np.array([list(owner.selection['thresholds'][k].values()) for k in owner.names],'f8')
    assert th.shape==(12,4)
    def py_pack(X,raw,basis,pr,group,prob,ss):
        dirs=np.column_stack([ss[k][0] for k in owner.names])
        op=np.column_stack([ss[k][1] for k in owner.names])
        threshold=np.column_stack([ss[k][1]>=t for k in owner.names for t in owner.selection['thresholds'][k].values()])
        out=np.ascontiguousarray(np.column_stack((X,raw[-1:],basis,pr,group,*prob.values(),dirs,op,threshold)),dtype='f8')
        assert out.shape==(1,492) and np.isfinite(out).all()
        return out
    def last(X,raw,meta,y,v):
        a=owner.unpack(raw,meta,y,v);ss,group,pr,prob,basis=score(a,raw)
        assert tuple(ss)==owner.names and basis.shape==(1,19)
        got=native.pack(X,raw[-1:],basis,pr,group,tuple(prob.values()),tuple(ss[k] for k in owner.names),th)
        if got is None:
            STATS['v5_pack_fallback']+=1;return py_pack(X,raw,basis,pr,group,prob,ss)
        if PARITY:check(got,py_pack(X,raw,basis,pr,group,prob,ss),'V5 492 fields');STATS['v5_pack_parity']+=1
        return got
    owner.authority_last=last
    return shared
def install_v7(owner):
    from sklearn.utils.extmath import row_norms,safe_sparse_dot
    import sklearn
    assert sklearn.__version__.startswith('1.8.')
    old=owner.members['memberships']
    pin(old.__code__.co_filename,'d6bd3a4156f0b44aa5b9a6bb80a2ccea67031ef1359fc992a34c4b102b8833d2')
    cols=owner.members['cols'];km=owner.b['km'];sc=owner.b['sc']
    centers=km.cluster_centers_
    assert centers.dtype==np.float32 and centers.shape==(96,len(cols))
    # Exactly the one-chunk f64 arithmetic in sklearn's f32 distance path.
    # Frozen owner, original centroid order, original argpartition tie order.
    Y=np.ascontiguousarray(centers,dtype='f8')
    # Make the private immutable copy, not the original frozen asset, read-only.
    Y.flags.writeable=False
    YY=row_norms(Y,squared=True)[None,:]
    assert len(cols)==128
    def memberships(x,s,k):
        if x.shape!=(1,278) or x.dtype!=np.float32 or s is not sc or k is not km or k.cluster_centers_ is not centers:
            STATS['v7_fallback']+=1;return old(x,s,k)
        z=np.clip(s.transform(x[:,cols]),-5,5)
        X=np.ascontiguousarray(z,dtype='f8')
        XX=row_norms(X,squared=True)[:,None]
        D=-2*safe_sparse_dot(X,Y.T,dense_output=True)
        D+=XX;D+=YY
        D=D.astype('f4');np.maximum(D,np.float32(0),out=D)
        j=np.argpartition(D,3,axis=1)[:,:4];d=np.take_along_axis(D,j,axis=1)
        w=np.exp(-(d-d.min(1,keepdims=True))/np.maximum(1.,d.mean(1,keepdims=True)*.15));w/=w.sum(1,keepdims=True)
        if PARITY:
            expected=owner.members['euclidean_distances'](z,centers,squared=True)
            check(D,expected,'V7 full distance matrix')
            a,b=old(x,s,k);check(j,a,'V7 four memberships');check(w,b,'V7 four weights')
            STATS['v7_parity']+=1
        STATS['v7_distance_calls']+=1
        return j,w
    owner.members['memberships']=memberships
    return memberships
def install(ns):
    stage=os.getenv('TL_V5V7_STAGE','all')
    if stage not in ('views','v5','v7','all'):raise ValueError(stage)
    if stage in ('views','all'):install_views(ns)
    if stage in ('v5','all'):install_v5(ns['v5'])
    if stage in ('v7','all'):install_v7(ns['v7'])
def receipt():return dict(stage=os.getenv('TL_V5V7_STAGE','all'),native=native.stats(),calls=dict(STATS))
