"""Pack only authenticated, already loaded specialist models. Runtime callbacks
are direct native C ABI pointers. Diagnostic mode compares complete packets
against the inherited implementation with a separate finite evidence book.
"""
from pathlib import Path
import ctypes as C
import numpy as np
import os,traceback
P=C.c_void_p;I=C.c_int
HERE=Path(__file__).resolve().parent
class NativeScoreGraph:
    def __init__(self,resident,ns,check):
        self.check=bool(check);self.lib=A=C.CDLL(str(HERE/'owner.so'));self.ns=ns
        self.bytes=0;self.fields={};self.calls={};self.max_abs={};self.discrete={};self.errors=[];self.owners=[];self.params=[]
        A.score_put.argtypes=[I,I,P,I];A.score_put.restype=I
        A.score_bind.argtypes=[P]*11;A.score_bind.restype=I
        A.score_work.argtypes=[I];A.score_work.restype=C.c_uint64
        def put(key,value,dtype,shape,allow_sentinel=False):
            v=np.ascontiguousarray(value,dtype=dtype)
            assert v.shape==shape and (allow_sentinel or np.isfinite(v).all()),(key,v.shape,shape)
            v=v.view();v.flags.writeable=False;self.params.append(v)
            assert A.score_put(key,{'f4':0,'f8':1,'i4':2}[dtype],v.ctypes.data,v.size),key
            self.bytes+=v.nbytes
        def scaler(key,sc,n,dtype):
            assert sc.with_mean and sc.with_std and sc.n_features_in_==n
            put(key,sc.mean_,dtype,(n,));put(key+1,sc.scale_,dtype,(n,))
        def logistic(key,mdl,n):
            assert mdl.coef_.shape==(1,n) and list(mdl.classes_)==[0,1]
            put(key,mdl.coef_[0],'f8',(n,));put(key+1,mdl.intercept_,'f8',(1,))
        def tree(model):
            return resident.id(model,'f4',0,model.best_iteration if model.best_iteration>0 else -1)
        def ridge(key,c,sc,model,n,m):
            c=np.asarray(c);assert c.shape==(n,)
            put(key,c,'i4',(n,));scaler(key+1,sc,n,'f4')
            assert model.coef_.dtype==np.float32 and model.intercept_.dtype==np.float32
            put(key+3,model.coef_.reshape(m,3*n),'f4',(m,3*n))
            put(key+4,np.asarray(model.intercept_).reshape(m),'f4',(m,))
        v5,lc,tr,v6,v7,v8,v10=(ns[k] for k in ('v5','lc','tr','v6','v7','v8','v10'))
        put(1,v5.cols,'i4',(132,));put(2,[v5.v4names.index(k) for k in v5.oldnames],'i4',(13,))
        put(3,[tree(v5.models[k].booster_) for k in v5.modelnames],'i4',(5,))
        au=v5.au
        # Authenticated equality was already checked by the inherited fusion
        # install. Recheck these three independent authority instances before
        # giving them a single immutable model and event-local computation.
        for obj in (lc,v6):
            for k in ('mean_','scale_'): np.testing.assert_array_equal(getattr(au['scaler'],k),getattr(obj.au['scaler'],k))
            for k in ('coef_','intercept_','classes_'): np.testing.assert_array_equal(getattr(au['fit']['Static_fusion'],k),getattr(obj.au['fit']['Static_fusion'],k))
            np.testing.assert_array_equal(au['volcuts'],obj.au['volcuts']);assert au['trendcut']==obj.au['trendcut']
        scaler(10,au['scaler'],19,'f8');logistic(12,au['fit']['Static_fusion'],19)
        put(14,au['volcuts'],'f8',(2,));put(15,[au['trendcut']],'f8',(1,))
        scaler(16,au['ctxscale'],8,'f8');logistic(18,au['fit']['Context_authority'],103)
        put(20,[x.coef_[0,0] for x in au['experts']],'f8',(19,));put(21,[x.intercept_[0] for x in au['experts']],'f8',(19,))
        put(22,[list(v5.selection['thresholds'][k].values()) for k in v5.names],'f8',(12,4))
        put(30,lc.seqcols,'i4',(78,));scaler(31,lc.sc,105,'f8')
        put(33,lc.groups.cluster_centers_,'f8',(32,105));put(34,lc.w,'f8',(106,4));put(35,lc.local,'f8',(32,106,4));put(36,list(lc.th.values()),'f8',(4,))
        for k,clock in enumerate(tr.clocks):
            b=100+10*k;sc,h=tr.models[clock]
            assert tuple(h)==('ex30','exlate','buy50','sell50')
            scaler(b,sc,135,'f8')
            put(b+2,np.column_stack([head.coef_[0] for head in h.values()]),'f8',(135,4))
            put(b+3,[head.intercept_[0] for head in h.values()],'f8',(4,))
            put(b+4,[list(tr.selection['thresholds'][clock+':'+name].values()) for name in tr.names],'f8',(4,4))
        scaler(200,v6.h['scaler'],389,'f4')
        for i,k in enumerate(('a0','a1','v0','v1')):
            put(202+i,v6.h['models'][k],'f4',(1168,2) if i<2 else (1168,))
        put(206,v6.h['clusters'].cluster_centers_,'f4',(64,110))
        for k in (0,1):
            for i,name,m in ((0,'actual',2),(5,'perfect',1)):
                c,sc,h=v7.h[f'{name}{k}'];ridge(300+20*k+i,c,sc,h,214,m)
            sc,h=v7.h[f'contrast{k}'];ridge(310+20*k,np.arange(278),sc,h,278,2)
        put(350,[tree(t.booster_) for k in (0,1) for t in v7.h[f'tree{k}']]+[tree(t.booster_) for k in (0,1) for t in v7.b['mods'][k]],'i4',(8,))
        put(351,v7.members['cols'],'i4',(128,));scaler(352,v7.b['sc'],128,'f4')
        put(354,v7.b['km'].cluster_centers_,'f4',(96,128));put(355,v7.b['masses'],'f8',(96,2,6));put(356,v7.b['glob'],'f8',(2,6))
        put(400,v8.cols,'i4',(96,))
        for mode in (0,1):
            for m in range(1,10):
                b=1000+(mode*9+m-1)*100
                for k,name in enumerate(('buy','sell')):put(b+k,v8.R[mode,m][name],'f8',(447,4))
                if m>1:
                    put(b+2,v8.O[mode,m],'f8',(447,8));put(b+3,v8.th[mode,m],'f8',(2,))
                    for k in (0,1):
                        for i,name,n,width in ((10,'raw',168,3),(15,'joint',187,3),(20,'actual',169,2),(25,'perfect',169,1)):
                            c,sc,h=v8.H[mode,m][name+str(k)];ridge(b+20*k+i,c,sc,h,n,width)
        for m in range(2,10):put(5000+m,[tree(v10.C[m])],'i4',(1,))
        for mode in (0,1):
            for m in range(1,10):
                b=5100+(mode*9+m-1)*10
                for i,(w,width) in enumerate(zip(v10.W[mode,m],(19,4,2))):put(b+i,w,'f4',(393,width))
                put(b+3,v10.R[mode,m],'f4',(393,2));put(b+4,v10.th[mode,m],'f8',(19,),allow_sentinel=True)
                if m>1:put(b+5,[tree(x) for x in v10.H[mode,m]],'i4',(2,))
        # Use the very same native BLAS loaded by pinned NumPy. No second BLAS
        # runtime or model inference library, no Python numerical call per event.
        libs=list((Path(np.__file__).resolve().parent.parent/'numpy.libs').glob('*openblas*.so'))
        assert len(libs)==1,libs
        self.blas=C.CDLL(str(libs[0]));W,h=resident.v5_window
        self.window=W;self.ref_h=h
        if check:
            self.h=W.v5_window_new();assert self.h and self.h!=h
        else:self.h=h
        def ptr(fn):return C.cast(fn,P)
        args=[ptr(resident.lib.bank_predict),*[ptr(getattr(self.blas,f'scipy_cblas_{k}64_')) for k in ('sgemv','dgemv','sdot','ddot')],self.h,*[ptr(getattr(W,'v5_window_'+k)) for k in ('begin','seal','observe','read','preview')]]
        assert A.score_bind(*args)
        # Scores are continuous numerical recomputations, all categorical group
        # identities, mode IDs, direction fields and thresholds are exact gates.
        d5=np.r_[410,420:432,444:492]
        dl=np.r_[106,119:124,125:129]
        dt=np.r_[139,141,143,145,147:163]
        d6=np.arange(455,460);d7=np.arange(306,310)
        d8=np.r_[207:211,418:422,422:424]
        d10=np.r_[640:661,1203:1224]
        self.configs=[('v5_cb','V5CB','v5',492,d5),('lc_cb','LCB','local',129,dl),('tr_cb','TRCB','transition',163,dt),('v6_cb','V6CB','v6',460,d6),('v7_cb','V7CB','v7',314,d7),('v8_cb','V8CB','v8',424,d8),('v10_cb','V10CB','v10',1224,d10)]
        for name,ty,symbol,width,discrete in self.configs:
            ref=ns[name];f=ns[ty]((f'score_{symbol}',A));self.owners.append(f)
            if check:ns[name]=self.wrap(ns[ty],symbol,width,discrete,f,ref)
            else:ns[name]=f
        print('NATIVE_SCORE_GRAPH_CONFIG',self.bytes,'bytes from frozen parameters; seven direct source boundaries; diagnostic='+str(bool(check)),flush=True)
    def wrap(self,ty,name,width,discrete,f,ref):
        @ty
        def compare(*args):
            try:
                expected=np.empty(width,'f8')
                assert ref(*args[:-1],expected.ctypes.data)==1, name+' reference callback'
                assert f(*args)==1,name+' native callback'
                got=np.ctypeslib.as_array((C.c_double*width).from_address(args[-1]))
                self.max_abs[name]=max(self.max_abs.get(name,0.),float(np.max(np.abs(got[np.isfinite(expected)]-expected[np.isfinite(expected)]),initial=0)))
                # Contiguous integer and calibration slots are non-negotiable.
                np.testing.assert_array_equal(got[discrete],expected[discrete],err_msg=name+' discrete authority')
                np.testing.assert_allclose(got,expected,rtol=8e-6,atol=8e-6,equal_nan=True,err_msg=name+' native packet')
                self.fields[name]=self.fields.get(name,0)+width;self.calls[name]=self.calls.get(name,0)+1;self.discrete[name]=self.discrete.get(name,0)+len(discrete)
                return 1
            except BaseException:
                err=traceback.format_exc();self.errors.append(err);print('NATIVE_SCORE_GRAPH_QC',name,err,flush=True);return 0
        return compare
    def receipt(self):
        names=('V5','V5_local','V5_transition','V6','V7','V8','V10','shared_authority_reads','teacher_deliveries','resident_tree_predictions','soft_memberships','failures')
        stats={k:int(self.lib.score_work(i)) for i,k in enumerate(names)}
        window={k:[int(self.window.v5_window_stat(self.h,i,j)) for j in range(9)] for i,k in enumerate(('likelihood','local_economic'))}
        if self.check:
            ref={k:[int(self.window.v5_window_stat(self.ref_h,i,j)) for j in range(9)] for i,k in enumerate(('likelihood','local_economic'))}
            assert window==ref,(window,ref)
            self.window.v5_window_free(self.h);self.h=None
        return dict(stats=stats,immutable_bytes=self.bytes,normal_python_inference_boundaries=0 if not self.check else None,reference_fields=self.fields,reference_calls=self.calls,discrete_checks=self.discrete,max_abs=self.max_abs,errors=self.errors,finite_window=window,diagnostic=self.check)
