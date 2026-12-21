"""Shared event-local math and V14/15 native state transport, no specialist merging.
All caches either immutable fitted data or scoped to the current callback.
"""
from collections import Counter
from memory import Window, Retention
from copy import copy
from pathlib import Path
import bisect,heapq,ctypes as C,inspect,ast
import numpy as np
from sklearn.cluster import KMeans,MiniBatchKMeans
from sklearn.cluster._kmeans import _labels_inertia
from sklearn.utils.extmath import row_norms,safe_sparse_dot
P=C.c_void_p;I=C.c_int;L=C.c_int64
ptr=lambda a:a.ctypes.data

class Fusion:
    def __init__(self,ns,check=False):
        self.check=check;self.count=Counter();self.seen=set()
        self.lib=C.CDLL(str(Path(__file__).with_name('policy_fusion.so')))
        self.lib.v14_route.argtypes=[I,I,I,L,L,I,I]+[P]*5;self.lib.v14_route.restype=I
        self.lib.v15_route.argtypes=[I,I,I,L,L,I,I,I]+[P]*6;self.lib.v15_route.restype=I
        for k in ('v5','lc','tr','v6','v7','v8','v10','v11'):
            self.kmeans_walk(ns[k])
        self.shared_authority(ns['v5'],ns['lc'],ns['v6'])
        self.bind5(ns['v5']);self.bind6(ns['v6']);self.bind7(ns['v7'])
        self.bind8(ns['v8']);self.bind10(ns['v10']);self.bind11(ns['v11'])
        self.scalar_bases(ns['v6'],ns['v7'],ns['v8']);self.transition(ns['tr'])
        if check:self.bind14(ns['v14']);self.bind15(ns['v15'])
        for v in ((12,13,14,15) if check else (12,13)):
            self.targets(ns[f'v{v}'],v)
    def audit(self,name,a,b):
        if not np.array_equal(a,b,equal_nan=True):raise RuntimeError(f'{name}: original expression mismatch')
        self.count[name+'_checked']+=1
    def kmeans_walk(self,obj):
        if id(obj) in self.seen:return
        self.seen.add(id(obj));tp=type(obj)
        if tp in (KMeans,MiniBatchKMeans) and hasattr(obj,'cluster_centers_'):
            old=obj.predict;centers=obj.cluster_centers_
            sw=np.ones(1,dtype=centers.dtype)
            def predict(x):
                if type(x) is not np.ndarray or x.shape!=(1,centers.shape[1]) or x.dtype!=centers.dtype or not np.isfinite(x).all():return old(x)
                a=np.ascontiguousarray(x);out=_labels_inertia(a,sw,centers,n_threads=obj._n_threads,return_inertia=False)
                self.count['cluster_native']+=1
                if self.check:self.audit('cluster_native',out,old(x))
                return out
            obj.predict=predict;self.count['cluster_models']+=1
        elif tp is dict:
            for x in obj.values():self.kmeans_walk(x)
        elif tp in (tuple,list):
            for x in obj:self.kmeans_walk(x)
        elif tp.__module__.startswith(('v5_','v6_','v7_','v8_','v10_','v11_')):
            for x in vars(obj).values():self.kmeans_walk(x)

    def shared_authority(self,*owners):
        # All three original authority objects load the same immutable fitted
        # static authority. Verify numerical identities before sharing any result.
        sc=[v.au['scaler'] for v in owners]
        heads=[v.au['fit']['Static_fusion'] for v in owners]
        for a in sc[1:]:
            assert type(a) is type(sc[0]) and a.get_params()==sc[0].get_params()
            for k in ('mean_','scale_','var_','n_features_in_'):
                assert np.array_equal(getattr(a,k),getattr(sc[0],k))
        for a in heads[1:]:
            assert type(a) is type(heads[0]) and a.get_params()==heads[0].get_params()
            for k in ('coef_','intercept_','classes_','n_features_in_'):
                assert np.array_equal(getattr(a,k),getattr(heads[0],k))
        # A single content-addressed slot per pure expression. Not a history
        # store, no timestamp/model-ID alias, no mutable cached result exposure.
        for name,models,attr in [('authority_scale',sc,'transform'),('authority_static',heads,'predict_proba')]:
            memo={}
            def make(obj,original,name,memo):
                def call(x,*args,**kwargs):
                    if type(x) is not np.ndarray or x.ndim!=2 or x.shape[0]!=1 or x.dtype not in (np.dtype('f4'),np.dtype('f8')) or args or kwargs:return original(x,*args,**kwargs)
                    key=(x.dtype.str,x.shape,x.tobytes(order='C'))
                    if memo.get('key')==key:
                        self.count[name+'_reused']+=1
                        result=memo['result']
                        if self.check:self.audit(name,result,original(x))
                        return result.copy()
                    result=original(x);memo.update(key=key,result=result.copy());return result
                return call
            for obj in models:setattr(obj,attr,make(obj,getattr(obj,attr),name,memo))

    def bind5(self,v):
        # One basis and normalized coordinate packet per current authority computation.
        old=v.authority;scope=v.score.__globals__;basis=v.basis;features=scope['features']
        def authority(*args):
            state={}
            def b(a):
                if state.get('a') is a:
                    self.count['v5_basis_reused']+=1;return state['basis']
                z=basis(a);state.clear();state.update(a=a,basis=z);return z
            def feat(a,inter):
                z0=b(a)
                if 'scaled' not in state:state['scaled']=np.clip(scope['scaler'].transform(z0),-6,6)
                else:self.count['v5_scaler_reused']+=1
                z=state['scaled']
                if inter:
                    c=np.clip(scope['ctxscale'].transform(a['context']),-5,5)
                    out=np.column_stack([z,c,(z[:,:,None]*c[:,None,:4]).reshape(len(z),-1)])
                else:out=z
                if self.check:self.audit('v5_features',out,features(a,inter))
                return out
            v.basis=b;scope['basis']=b;scope['features']=feat
            try:return old(*args)
            finally:v.basis=basis;scope['basis']=basis;scope['features']=features
        v.authority=authority

    def bind6(self,v):
        old=v.calculate;sc=v.h['scaler']
        def calculate(*args):
            transform=sc.transform;state={}
            def once(x,copy=None):
                # The two original calls use the same immutable features object.
                if state.get('x') is x and (copy is None or copy is True):
                    self.count['v6_scaler_reused']+=1
                    if self.check:self.audit('v6_scaler',state['y'],transform(x,copy=copy))
                    return state['y'].copy()
                y=transform(x,copy=copy);state.update(x=x,y=y.copy());return y
            sc.transform=once
            try:return old(*args)
            finally:sc.transform=transform
        v.calculate=calculate

    def bind7(self,v):
        # Frozen centroid geometry and norms, not cached classifications.
        old=v.members['euclidean_distances'];centers=v.b['km'].cluster_centers_
        y64=centers.astype('f8',copy=True);yn=row_norms(y64,squared=True)[None,:]
        def distance(x,y,**kw):
            if y is not centers or type(x) is not np.ndarray or x.shape!=(1,y.shape[1]) or x.dtype!=y.dtype or kw!={'squared':True} or not np.isfinite(x).all():return old(x,y,**kw)
            xx=x.astype('f8',copy=False);xn=row_norms(xx,squared=True)[:,None]
            result=-2*safe_sparse_dot(xx,y64.T,dense_output=True);result+=xn;result+=yn
            if x.dtype==np.float32:result=result.astype('f4')
            np.maximum(result,0,out=result);self.count['v7_centroid_geometry_reused']+=1
            if self.check:self.audit('v7_distances',result,old(x,y,**kw))
            return result
        v.members['euclidean_distances']=distance

    def bind8(self,v):
        old=v.calculate;ref=v.opp['calc']
        def calculate(*args):
            memo={}
            def opportunity(a,s,z,w,variant):
                if memo.get('z') is not z or memo.get('w') is not w:
                    p=(z@w).reshape(-1,2,4);win=np.clip(p[:,:,0],0,1);u=p[:,:,1];r=np.clip(p[:,:,2],0,1);worst=p[:,:,3]
                    q=.50*win+.30*r+.10*np.tanh(u)+.10*np.tanh(worst)
                    memo.update(z=z,w=w,q=q)
                else:self.count['v8_opportunity_projection_reused']+=1
                q=memo['q'];side=s.copy()
                if variant==1:
                    diff=q[:,1]-q[:,0];mask=np.abs(diff)>.045;side[mask]=(diff[mask]>0).astype('i4')
                ix=np.arange(len(a));op=a['p'][ix,1+side];new=q[ix,side]
                score=.60*op+.40*new if variant==0 else .35*op+.65*new
                if self.check:
                    a0,b0=ref(a,s,z,w,variant);self.audit('v8_opportunity_score',score,a0);self.audit('v8_opportunity_side',side,b0)
                return score,side
            v.opp['calc']=opportunity
            try:return old(*args)
            finally:v.opp['calc']=ref
        v.calculate=calculate

    def scalar_bases(self,v6,v7,v8):
        self.feature=C.CDLL(str(Path(__file__).with_name('feature_pack.so')))
        self.feature.tl_basis_pack.argtypes=[P,P,P,I,I,P];self.feature.tl_basis_pack.restype=I
        self.feature.tl_phi_pack.argtypes=[P,P];self.feature.tl_phi_pack.restype=I
        for name,scope,leading in [('v6',v6.f,True),('v7',v7.f,False),('v8',v8.fit,False)]:
            key='transform' if leading else 'basis';original=scope[key]
            def make(name,original,leading):
                packed={}
                def basis(x,sc):
                    if type(x) is not np.ndarray or x.ndim!=2 or x.shape[0]!=1 or x.dtype!=np.float32 or not sc.copy or not sc.with_mean or not sc.with_std or not x.flags.c_contiguous or not np.isfinite(x).all():
                        return original(x,sc)
                    n=x.shape[1];lo=int(leading)
                    if id(sc) not in packed:
                        packed[id(sc)]=(sc,np.ascontiguousarray(sc.mean_,'f4'),np.ascontiguousarray(sc.scale_,'f4'))
                    owner,mu,sd=packed[id(sc)];assert owner is sc and len(mu)==len(sd)==n
                    out=np.empty((1,lo+3*n),'f4')
                    assert self.feature.tl_basis_pack(ptr(x),ptr(mu),ptr(sd),n,lo,ptr(out))
                    # The nonlinear operation must use the original NumPy SIMD
                    # implementation to avoid small libm differences.
                    np.tanh(out[:,lo:lo+n],out=out[:,lo+n:lo+2*n])
                    self.count[name+'_native_feature_packets']+=1
                    if self.check:self.audit(name+'_native_feature_packet',out,original(x,sc))
                    return out
                return basis
            scope[key]=make(name,original,leading)
        reference=v8.phi
        def phi(x):
            if type(x) is not np.ndarray or x.shape!=(1,187) or x.dtype!=np.float32:return reference(x)
            z=np.tanh(x.astype('f4'));out=np.empty((1,447),'f4')
            assert self.feature.tl_phi_pack(ptr(z),ptr(out))
            self.count['v8_native_phi_packets']+=1
            if self.check:self.audit('v8_native_phi_packet',out,reference(x))
            return out
        v8.phi=phi

    def transition(self,v):
        original=v.calculate
        packed={clock:(np.column_stack([heads[h].coef_[0] for h in heads]),np.array([heads[h].intercept_[0] for h in heads])) for clock,(sc,heads) in v.models.items()}
        # Preserve the separate timing-clock model families and all thresholds.
        def calculate(raw,dt,trig,feature,kind):
            if len(raw)!=1:return original(raw,dt,trig,feature,kind)
            clock=v.clocks[kind];a=dict(ps=raw[:,:5],base=raw[:,5],opp=raw[:,6:8],diff=raw[:,8:21],context=raw[:,21:29],dt=np.asarray(dt,'i8'))
            r=np.zeros(len(raw),v.dtype);r['decision']=trig;r['x']=feature
            x=v.basis(a,r);sc,heads=v.models[clock];X=np.clip(sc.transform(x),-6,6);w,b=packed[clock]
            logits=X@w+b;pp=1/(1+np.exp(-np.clip(logits,-40,40)))
            p={h:pp[:,j] for j,h in enumerate(heads)};n=np.arange(len(r));old=(a['base']>.5).astype(int);oldopp=a['opp'][n,old]
            d=(.6*p['ex30']+.4*p['exlate']>.5).astype(int);ev=np.column_stack([p['buy50'],p['sell50']]);e=ev.argmax(1);combined=.6*oldopp+.4*ev[n,d]
            result={'Parent_direction':(old,oldopp),'Transition_direction':(d,oldopp),'Economic_direction':(e,oldopp),'Transition_joint':(d,combined)}
            assert tuple(result)==v.names
            pairs=np.column_stack([np.column_stack(result[k]) for k in v.names]);threshold=np.column_stack([result[k][1]>=t for k in v.names for t in v.selection['thresholds'][clock+':'+k].values()])
            out=np.ascontiguousarray(np.column_stack((x,pp,pairs,threshold)),'f8');assert out.shape==(1,163) and np.isfinite(out).all()
            self.count['v5_transition_bank_reused']+=1
            if self.check:self.audit('v5_transition',out,original(raw,dt,trig,feature,kind))
            return out
        v.calculate=calculate

    def bind10(self,v):
        old=v.static;ref=v.r['scores'];scopes=(v.r,v.e,v.c)
        def unique(a,b,base,z,coef):
            # The original 9 named score packs consist of 4 distinct
            # numerical coordinate packets. Preserve nine named entries.
            w,wa,wv=coef;n=len(a);p=(z@w[:,:16]).reshape(n,2,8);g=z@w[:,16:]
            p[:,:,:3]=np.minimum.accumulate(np.clip(p[:,:,:3],0,1),axis=2);p[:,:,3:5]=np.clip(p[:,:,3:5],0,1);p[:,:,5]=np.clip(p[:,:,5],0,1);p[:,:,7]=np.clip(p[:,:,7],0,1)
            actual=(z@wa).reshape(n,2,2);virtual=z@wv;op=a['p'][:,1:3];pr=p[:,:,0]
            tail=.35*pr+.20*p[:,:,1]+.15*p[:,:,2]+.12*p[:,:,3]+.10*p[:,:,4]+.08*p[:,:,5]
            cash=.30*pr+.20*p[:,:,1]+.16*p[:,:,2]+.16*p[:,:,3]+.12*np.tanh(p[:,:,6])+.06*p[:,:,7]
            adv=.5*(pr[:,1]-pr[:,0])+.25*np.tanh(p[:,1,6]-p[:,0,6])+.15*(actual[:,1,0]-actual[:,0,0])+.10*(virtual[:,1]-virtual[:,0]);d=.70*np.tanh(b['score']*3)+.30*adv
            joint=.50*tail+.35*cash+.15*np.clip(actual[:,:,0],0,1)
            g0=np.tanh(np.maximum(0,g[:,0]));g1=np.tanh(g[:,1:3])
            def pack(val,weight):
                sc=(1-weight)*op+weight*val
                return np.column_stack([sc,pr,d,g0,g1]).astype('f4')
            t=pack(tail,.32);c=pack(cash,.32);j=pack(joint,.32);k=pack(joint,.25)
            self.count['v10_identical_packs_avoided']+=5
            ans=[t,c,t,t,j,j,j,j,k]
            if self.check:
                for x,y in zip(ans,ref(a,b,base,z,coef)):self.audit('v10_unique_scores',x,y)
            return ans
        def static(*args,**kwargs):
            memo={}
            def scores(a,b,base,z,coef):
                inputs=(a,b,base,z,coef);key=tuple(map(id,inputs))
                if key not in memo:
                    vals=unique(*inputs);memo[key]=(inputs,vals)
                else:
                    saved,vals=memo[key]
                    assert all(x is y for x,y in zip(saved,inputs))
                    self.count['v10_scorepack_reused']+=1
                    if self.check:
                        rr=ref(*inputs)
                        for x,y in zip(vals,rr):self.audit('v10_scores',x,y)
                # Both original consumers copy before modifying their selected packet.
                return vals
            for d in scopes:d['scores']=scores
            try:return old(*args,**kwargs)
            finally:
                for d in scopes:d['scores']=ref
        v.static=static

    def bind11(self,v):
        old=v.r['codes_for'];weights={}
        lib=C.CDLL(str(Path(__file__).with_name('feature_pack.so')))
        lib.tl_sign_pack.argtypes=[P,I,P];lib.tl_sign_pack.restype=I
        def codes(x):
            n=x.shape[1]
            if n not in weights:
                weights[n]=np.random.default_rng(4911).choice(np.array([-1,1],'f4'),(n,32))
            else:self.count['v11_projection_bank_reused']+=1
            z=x@weights[n]
            if z.dtype!=np.float32 or not z.flags.c_contiguous:return old(x)
            out=np.empty((len(x),4),'u2');assert lib.tl_sign_pack(ptr(z),len(x),ptr(out))
            self.count['v11_native_sign_packets']+=1
            if self.check:self.audit('v11_codes',out,old(x))
            return out
        v.r['codes_for']=codes

    def bind14(self,v):
        ref=copy(v);ref.byid={};ref.month=-1
        original_reset=v.reset
        memory_state=Retention(v,14,self.count)
        def reset(m):
            if memory_state.last>=0:raise RuntimeError("V14 unauthorized family transition")
            original_reset(m);v.slots=np.full((16,3),-1,'i8');v.last=np.full(16,-1,'i4')
            v.full_dt=[Window(),Window()];v.full=[Window(),Window()]
        th={k:np.ascontiguousarray(x,'f8') for k,x in v.th.items()}
        def policy(m,pop,mask,dt,t,d,f,x,p):
            if m!=v.month:reset(m)
            assert d not in v.byid and f==d+1
            out=np.empty(16,'i4')
            for md in range(2):
                parent=int(p[md]);ends=v.parent_ends[md]
                if parent>=0:
                    while ends and ends[0]<dt:heapq.heappop(ends)
                    if len(ends)==2:v.full_dt[md].append(dt);v.full[md].append(d)
                    heapq.heappush(ends,t+30000)
                assert self.lib.v14_route(m,pop,mask,dt,t,f,parent,ptr(x[351+33*md:]),ptr(th[md,m]),ptr(v.slots[8*md:]),ptr(v.last[8*md:]),ptr(out[8*md:]))
            v.byid[d]=dict(m=m,pop=pop,mask=mask,dt=dt,t=t,p=p.copy(),o=out.copy(),y=None)
            self.count['v14_policy_fused']+=1
            if self.check:
                self.audit('v14_decisions',out,ref.policy(m,pop,mask,dt,t,d,f,x,p))
                self.audit('v14_slots',v.slots,ref.slots);self.audit('v14_reservations',v.last,ref.last)
                assert v.full_dt==ref.full_dt and v.full==ref.full and v.parent_ends==ref.parent_ends
            memory_state.offer(d,dt)
            return out
        v.policy=policy
        import textwrap
        src=textwrap.dedent(inspect.getsource(type(v).teach))
        before='bisect.bisect_right(self.full_dt[mode],dt)'
        assert src.count(before)==1
        src=src.replace(before,'bisect.bisect_right(self.full_dt[mode],dt,lo=self.full_dt[mode].base)')
        env=dict(type(v).teach.__globals__);exec(compile(src,'v14_bounded_teacher','exec'),env)
        bounded=env['teach']
        def teacher(*args):
            out=bounded(v,*args);memory_state.taught(args[5],args[7]);return out
        v.teach=teacher

    def bind15(self,v):
        ref=copy(v);ref.byid={};ref.month=-1;reset_ref=v.reset
        memory_state=Retention(v,15,self.count)
        def reset(m):
            if memory_state.last>=0:raise RuntimeError('V15 unauthorized family transition')
            reset_ref(m);v.slots=np.full((24,3),-1,'i8');v.last=np.full(24,-1,'i4')
            v.offer_dt=[Window(),Window()];v.offer_ids=[Window(),Window()]
        th={k:np.ascontiguousarray(x,'f8') for k,x in v.th.items()}
        fb={k:np.ascontiguousarray(x,'u1') for k,x in v.fallback.items()}
        def policy(m,pop,mask,old,dt,t,d,f,x,p):
            if m!=v.month:reset(m)
            assert d not in v.byid and f==d+1
            out=np.empty(30,'i4');snap=[]
            for md in range(2):
                parent=int(p[md]);ps=v.parent_slot[md];pl=v.parent_last[md];pf,pr=v.occupancy(ps,dt)
                press=min(2,max(0,(len(v.offer_dt[md])-bisect.bisect_left(v.offer_dt[md],dt-90000,lo=v.offer_dt[md].base))//3))
                state=((len(pf)-1)*4+pr)*3+press;out[24+3*md:27+3*md]=len(pf),state,press;snap.append((ps.copy(),pl,len(v.offer_ids[md])))
                if parent>=0:
                    assert pf and f!=pl,'original fixed parent schedule exceeds capacity'
                    ps[pf[0]]=t+30000;v.parent_last[md]=f;v.offer_dt[md].append(dt);v.offer_ids[md].append(d)
                assert self.lib.v15_route(pop,mask,old,dt,t,f,parent,press,ptr(x[661+113*md:]),ptr(th[md,m]),ptr(fb[md,m]),ptr(v.slots[12*md:]),ptr(v.last[12*md:]),ptr(out[12*md:]))
            v.byid[d]=dict(m=m,pop=pop,mask=mask,old=old,dt=dt,t=t,p=p.copy(),o=out.copy(),snap=snap,y=None)
            self.count['v15_policy_fused']+=1
            if self.check:
                self.audit('v15_decisions',out,ref.policy(m,pop,mask,old,dt,t,d,f,x,p))
                self.audit('v15_slots',v.slots,ref.slots);self.audit('v15_reservations',v.last,ref.last)
                assert v.parent_slot==ref.parent_slot and v.parent_last==ref.parent_last and v.offer_dt==ref.offer_dt and v.byid[d]['snap']==ref.byid[d]['snap']
            memory_state.offer(d,dt)
            return out
        v.policy=policy
        # Exact teacher window: stop creating a copy of the entire suffix.
        # Extract only this protected method, replacing the one source expression.
        src=inspect.getsource(type(v).teach)
        import textwrap
        src=textwrap.dedent(src)
        before='self.offer_ids[mode][k:]'
        assert src.count(before)==1
        src=src.replace(before,'self.offer_ids[mode][k:bisect.bisect_right(self.offer_dt[mode],dt+90000,lo=self.offer_dt[mode].base)]')
        env=dict(type(v).teach.__globals__);exec(compile(src,'v15_bounded_teacher','exec'),env)
        original=v.teach;bounded=env['teach']
        def teacher(*args):
            out=bounded(v,*args);self.count['v15_bounded_teacher']+=1
            if self.check:self.audit('v15_teacher',out,original(*args))
            memory_state.taught(args[6],args[8]);return out
        v.teach=teacher

    def targets(self,v,version):
        # Each call creates a single immutable observation. Cache label vectors by identity
        # and side only for the duration of that same target packet.
        # V12 targ takes slices generated independently, so no unsafe identity assumption.
        if version==12:return
        key='targets' if version==13 else 'labels';old=v.targets;ref=v.r[key]
        def targets(*args):
            cache={}
            def label(*a):
                k=(id(a[0]),int(a[-1]))
                if k in cache:
                    first,x=cache[k]
                    same=first[0] is a[0] and len(first)==len(a) and all(np.array_equal(u,w) for u,w in zip(first[1:],a[1:]))
                    if same:
                        self.count[f'v{version}_teacher_labels_reused']+=1
                        if self.check:self.audit(f'v{version}_teacher_labels',x,ref(*a))
                        return x.copy()
                x=ref(*a);cache[k]=(a,x.copy());return x
            v.r[key]=label
            try:return old(*args)
            finally:v.r[key]=ref
        v.targets=targets
    def receipt(self):return dict(self.count)
