"""Private runtime fast paths for immutable fitted heads, with exact reference audit."""
from collections import Counter, deque
import ctypes as C
from pathlib import Path
import types
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge, LinearRegression, LogisticRegression
from sklearn.utils.extmath import safe_sparse_dot

class Bridge:
    def __init__(self, ns, check=False):
        self.check=check; self.calls=Counter(); self.models=Counter(); self.fallback=Counter()
        self.seen=set(); self.v12=None; self.streams={}; self.month_rows={}
        self.lib=C.CDLL(str(Path(__file__).with_name('v12_stream_core.so')))
        for n,args,ret in [('new',[],C.c_void_p),('free',[C.c_void_p],None),
                ('observe',[C.c_void_p,C.c_int64,C.c_int,C.c_int,C.c_void_p,C.c_void_p,C.c_int],None),
                ('decide',[C.c_void_p,C.c_int64,C.c_int,C.c_int,C.c_float,C.c_float],C.c_int)]:
            f=getattr(self.lib,'v12_stream_'+n);f.argtypes=args;f.restype=ret
        for k in ['v3', 'v4', 'v5', 'v6', 'v7', 'v8', 'v9', 'v10', 'v11', 'v12', 'v13', 'v14', 'v15', 'v16', 'v17', 'v18', 'v19', 'v20', 'v21', 'trans']:
            if k in ns:self.walk(ns[k])
        if 'v12' in ns:self.bind_v12(ns['v12'])
        if 'v13' in ns:self.bind_v13(ns['v13'])

    def walk(self, obj):
        if id(obj) in self.seen:return
        self.seen.add(id(obj))
        cls=type(obj)
        if cls is StandardScaler:
            if not hasattr(obj,'n_features_in_'):return
            old=obj.transform
            def transform(x,copy=None):
                if not self.valid(obj,x) or (copy if copy is not None else obj.copy)!=True:
                    self.fallback['scaler']+=1;return old(x,copy=copy)
                out=x.copy(order='K')
                if obj.with_mean:out-=obj.mean_.astype(out.dtype,copy=False)
                if obj.with_std:out/=obj.scale_.astype(out.dtype,copy=False)
                return self.verify('scaler',out,old,x,copy=copy)
            obj.transform=transform;self.models['scaler']+=1;return
        if cls in (Ridge,LinearRegression,LogisticRegression):
            if not hasattr(obj,'coef_'):return
            name='logistic' if cls is LogisticRegression else 'linear'
            attr='decision_function' if cls is LogisticRegression else '_decision_function'
            old=getattr(obj,attr)
            def predict(x):
                if not self.valid(obj,x):
                    self.fallback[name]+=1;return old(x)
                c=obj.coef_;ct=c if c.ndim==1 else c.T
                out=(safe_sparse_dot(x,ct,dense_output=True) if name=='logistic' else x@ct)+obj.intercept_
                if name=='logistic' and out.ndim>1 and out.shape[1]==1:out=out.reshape(-1)
                return self.verify(name,out,old,x)
            setattr(obj,attr,predict);self.models[name]+=1;return
        if cls is dict:
            for a in obj.values():self.walk(a)
        elif cls in (list,tuple):
            for a in obj:self.walk(a)
        elif cls.__module__.startswith(('v3_','v4_','v5_','v6_','v7_','v8_','v9_','v10_','v11_','v12_','v13_','v14_','v15_','v16_','v17_','v18_','v19_','v20_','v21_','r99_','r61_','transition')):
            for a in vars(obj).values():self.walk(a)

    @staticmethod
    def valid(obj,x):
        return (type(x) is np.ndarray and x.ndim==2 and x.shape[0]==1
                and x.shape[1]==obj.n_features_in_ and x.dtype in (np.dtype('f4'),np.dtype('f8'))
                and np.isfinite(x).all())

    def verify(self,name,out,old,*args,**kwargs):
        self.calls[name]+=1
        if self.check:
            ref=old(*args,**kwargs)
            if out.dtype!=ref.dtype or not np.array_equal(out,ref,equal_nan=True):
                raise RuntimeError(f'{name}: bit-exact frozen head disagreement')
            self.calls[name+'_checked']+=1
        return out

    def bind_v12(self,v):
        self.v12=v;reference=v.streaming;old_policy=v.policy
        # Authoritative append order. Index by actual source identity, not by quote calendar.
        def policy(*args):
            result=old_policy(*args);row=v.rows[args[4]]
            self.month_rows.setdefault(row['month'],[]).append(row)
            return result
        def previous(m,mode,years=1):
            H=[]
            for mm in range(max(1,m-years),m):
                rows=self.month_rows.get(mm)
                if not rows:return []
                end=max(r['dt'] for r in rows)
                valid=[r for r in rows if r['t']+32000<end and r['label'] is not None and v.parent_side(r['parent'],mode)>=0]
                if not valid:return []
                H.append(valid)
            return H
        def stream(m,mode,r,base):
            key=(m,mode)
            if key not in self.streams:self.streams[key]=[self.lib.v12_stream_new(),deque(),-1,False]
            st=self.streams[key];dt=r['dt'];pending=st[1]
            # Missing/delayed labels change the old prefix result retrospectively; never guess.
            if st[3] or dt<st[2]:
                self.fallback['r62']+=1;st[3]=True;return reference(m,mode,r,base)
            for a,s,p in pending:
                if a['t']+32000>dt:break
                if a['label'] is None or a['teacher']>r['decision']:
                    self.fallback['r62_late_teacher']+=1;st[3]=True;return reference(m,mode,r,base)
            while pending and pending[0][0]['t']+32000<=dt:
                a,s,p=pending.popleft();y=np.ascontiguousarray(a['label'][1:3],dtype='i4')
                self.lib.v12_stream_observe(st[0],dt,a['g'],s,p.ctypes.data,y.ctypes.data,int(a['label'][0]))
                self.calls['r62_mature']+=1
            sc,pr,_=v.fields(r['x'],mode);tb=v.cal[mode,m]['R61_competing'][r['g'],base]
            out=self.lib.v12_stream_decide(st[0],dt,r['g'],base,sc[int(tb[0])],tb[1])
            pending.append((r,out,np.ascontiguousarray(pr,'f4')));st[2]=dt;self.calls['r62']+=1
            if self.check:
                if reference(m,mode,r,base)!=out:raise RuntimeError('R62 exact causal stream disagreement')
                self.calls['r62_checked']+=1
            return out
        v.policy=policy;v.prev_rows=previous;v.streaming=stream

    def bind_v13(self,v):
        lib=C.CDLL(str(Path(__file__).with_name('v13_batch.so')))
        P=C.c_void_p;I=C.c_int;L=C.c_int64
        step=lib.v13_batch_step;step.argtypes=[P,P,L,L,I,I,I,P,P,P,P,P];step.restype=I
        mature=lib.v13_batch_mature;mature.argtypes=[P,P,I,I,I,I];mature.restype=I
        orig=v.incremental;reset=v.reset_stream;teach=v.teach
        step_ptr=C.cast(v.streamlib.v13_router_step,P);mature_ptr=C.cast(v.streamlib.v13_router_mature,P)
        state={'handles':None,'shadow':[],'m':None}
        self.v13_state=state;self.v13_lib=v.streamlib
        def reset_stream(m):
            reset(m)
            for h in state['shadow']:v.streamlib.v13_router_free(h)
            state['shadow']=[];state['m']=m
            state['handles']=(P*len(v.stream))(*v.stream) if v.stream else None
            if self.check and m>=3:
                state['shadow']=[v.streamlib.v13_router_new(int(k==5)) for mode in range(2) for k in range(11)]
                assert all(state['shadow'])
            state['th']=np.ascontiguousarray([v.th[mode,m] for mode in range(2)],dtype='f8')
            state['ft']=np.ascontiguousarray([v.ft[mode,m] for mode in range(2)],dtype='f8')
        def incremental(m,pop,mask,dt,t,d,f,x,p):
            xx=np.ascontiguousarray(x,'f4');pp=np.ascontiguousarray(p,'i4');out=np.empty(22,'i4')
            assert state['m']==m and state['handles'] is not None
            assert step(step_ptr,state['handles'],dt,t,f,pop,mask,xx.ctypes.data,pp.ctypes.data,state['th'].ctypes.data,state['ft'].ctypes.data,out.ctypes.data)
            self.calls['v13_batched']+=1
            if self.check:
                current=v.stream;v.stream=state['shadow']
                try:ref=orig(m,pop,mask,dt,t,d,f,x,p)
                finally:v.stream=current
                if not np.array_equal(ref,out):raise RuntimeError('V13 fused transport decision mismatch')
                self.calls['v13_checked']+=1
            return out
        def teacher(m,pop,mask,dt,t,d,ordinal,x,o,y,near):
            r=v.byid[d]
            # Preserve the original target/teacher identity assertions and maturity semantics.
            assert r['m']==m and r['dt']==dt and r['t']==t and np.array_equal(o,r['o'])
            if r['y'] is None and v.month==m and state['handles'] is not None:
                assert mature(mature_ptr,state['handles'],r['f'],int(y[0]),int(y[1]),int(y[2]))
                if self.check:
                    for h in state['shadow']:assert v.streamlib.v13_router_mature(h,r['f'],int(y[0]),int(y[1]),int(y[2]))
                self.calls['v13_mature_batched']+=1
            r['y']=y.copy();r['teacher']=ordinal
            return v.targets(pop,mask,y,near,o)
        v.reset_stream=reset_stream;v.incremental=incremental;v.teach=teacher

    def receipt(self):
        return dict(models=dict(self.models),calls=dict(self.calls),fallback=dict(self.fallback),
                    stream_pending={str(k):len(s[1]) for k,s in self.streams.items()})
    def close(self):
        for s in self.streams.values():self.lib.v12_stream_free(s[0])
        self.streams.clear()
        if hasattr(self,'v13_state'):
            for h in self.v13_state['shadow']:self.v13_lib.v13_router_free(h)
            self.v13_state['shadow'].clear()
