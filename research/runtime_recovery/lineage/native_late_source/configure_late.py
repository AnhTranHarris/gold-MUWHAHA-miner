"""Bind native V12/V13 direct callbacks to authenticated frozen parameters.
Only the current V12 offer is exposed to the inherited source-adviser port.
Diagnostic mode retains separate old Python policies/teachers for comparisons.
"""
import ctypes as C
from pathlib import Path
import numpy as np
import traceback
from collections import Counter
P=C.c_void_p;I=C.c_int;L=C.c_int64
class CurrentV12:
    def __init__(self,lib):self.lib=lib;self.reads=0
    def get(self,d,default=None):
        m=(L*4)();p=self.lib.late_v12_current(d,m)
        if not p:return default
        self.reads+=1
        x=np.ctypeslib.as_array((C.c_double*631).from_address(p));x.flags.writeable=False
        return dict(decision=int(m[0]),dt=int(m[1]),g=int(m[2]),t=int(m[3]),x=x)
    def __getitem__(self,d):
        r=self.get(d)
        if r is None:raise KeyError(d)
        return r
    def __len__(self):return 0 # no Python historical rows, publication is a native view
class CurrentV16:
    """One published source offer; absolute ordinal without a row journal."""
    def __init__(self,lib):self.lib=lib;self.row=None;self.count=0
    def publish(self,d):
        m=(L*4)();p=(P*6)();assert self.lib.late_v16_current(m,p) and int(m[0])==d
        def view(i,ty,shape):
            n=int(np.prod(shape));z=np.ctypeslib.as_array((ty*n).from_address(p[i])).reshape(shape);z.flags.writeable=False;return z
        self.row=dict(d=int(m[0]),dt=int(m[1]),t=int(m[2]),x=view(0,C.c_float,(790,)),raw_mask=view(1,C.c_int32,(2,)),mask=view(2,C.c_int32,(2,)),p=view(3,C.c_int8,(2,)),original_policy_out=view(4,C.c_int32,(32,)),pre=view(5,L,(2,2,3)))
        self.count+=1
        return self.row
    def __len__(self):return self.count
    def __getitem__(self,k):
        if self.row is None or k not in (-1,self.count-1):raise IndexError('V16 current publication only')
        return self.row

class LateSource:
    def __init__(self,ns,check):
        self.check=bool(check);self.lib=A=C.CDLL(str(Path(__file__).resolve().parent/'owner.so'))
        self.params=[];self.stats={};self.errors=[];self.bytes=0;self.owners=[]
        A.late_put.argtypes=[I,I,P,I];A.late_put.restype=I
        A.late_bind.argtypes=[P,P];A.late_bind.restype=I
        A.late_v12_current.argtypes=[I,P];A.late_v12_current.restype=P
        A.late_stat.argtypes=[I];A.late_stat.restype=C.c_uint64
        A.late_book.argtypes=[I,I];A.late_book.restype=C.c_uint64
        A.late_close.argtypes=[];A.late_close.restype=None
        def put(id,x,shape,dtype,sentinel=False):
            z=np.ascontiguousarray(x,dtype=dtype);assert z.shape==shape and (sentinel or np.isfinite(z).all()),(id,z.shape,shape)
            z=z.view();z.flags.writeable=False;self.params.append(z);self.bytes+=z.nbytes
            assert A.late_put(id,0 if dtype=='f4' else 1,z.ctypes.data,z.size)
        v=ns['v12'];w=ns['v13']
        for m in range(1,10):
            put(300+m,[w.th[mode,m] for mode in (0,1)],(2,8,2),'f8',True)
            put(400+m,[w.ft[mode,m] for mode in (0,1)],(2,3,2,3),'f8',True)
            for mode in (0,1):
                if m>=3:
                    names=('R57_buy','R58_sell','R59_formation','R60_dual','R61_competing')
                    path=('R63_first_passage','R64_exclusive','R65_path_ensemble')
                    put(100+mode*10+m,[v.cal[mode,m][k] for k in names],(5,4,2,2),'f4',True)
                    put(200+mode*10+m,[v.pcal[mode,m][k] for k in path],(3,4,2,2),'f4',True)
                if m>=2:
                    for s in (0,1):
                        b=1000+100*m+20*mode+10*s
                        for k,name,shape in [(0,'global_w',(86,5)),(1,'local',(3,86,5)),(2,'actual',(86,3)),(3,'virtual',(86,)),(4,'neighbor',(86,)),(5,'coverage',(86,))]:
                            put(b+k,w.H[mode,m][f'{s}_{name}'],shape,'f4')
                        put(b+6,w.L[mode,m][str(s)],(86,2),'f4')
        libs=list((Path(np.__file__).resolve().parent.parent/'numpy.libs').glob('*openblas*.so'));assert len(libs)==1
        self.blas=C.CDLL(str(libs[0]))
        specs=[('V12POL','v12_policy',28,'i4'),('V12TEACH','v12_teach',46,'f8'),('V13CB','v13_cb',264,'f8'),('V13POL','v13_policy',22,'i4'),('V13TEACH','v13_teach',44,'f8')]
        symbols=['late_v12_policy','late_v12_teach','late_v13_static','late_v13_policy','late_v13_teach']
        for (ty,name,n,dtype),sym in zip(specs,symbols):
            fn=ns[ty]((sym,A));self.owners.append(fn)
            ns[name]=self.wrap(ns[ty],name,n,dtype,fn,ns[name]) if check else fn
        self.current=None
        if not check:self.current=v.rows=CurrentV12(A)
        # Reuse existing V16 capacity router. No second frozen bank or step implementation.
        v16=ns['v16'];self.source_packet=C.CDLL(str(Path(__file__).resolve().parent.parent/'tl_native_source_routes/source_packet.so'))
        A.late_v16_bind.argtypes=[P,I,P];A.late_v16_bind.restype=I
        A.late_v16_current.argtypes=[P,P];A.late_v16_current.restype=I
        A.late_v16_stat.argtypes=[I];A.late_v16_stat.restype=C.c_uint64
        for m in range(1,10):
            put(500+m,[v16.th[md,m] for md in (0,1)],(2,16,2),'f8',True)
            fb=np.ascontiguousarray([v16.fb[md,m] for md in (0,1)],'u1');assert fb.shape==(2,16)
            fb.flags.writeable=False;self.params.append(fb);self.bytes+=fb.nbytes
            assert A.late_v16_bind(C.cast(self.source_packet.native_r99_step,P),m,fb.ctypes.data)
        assert A.late_bind(*[C.cast(getattr(self.blas,'scipy_cblas_'+k+'64_'),P) for k in ('sgemv','sdot')])
        policy=ns['V16POL'](('late_v16_policy',A));teacher=ns['V16TEACH'](('late_v16_teach',A));self.owners.extend((policy,teacher))
        self.current16=None;self.publication=None
        if check:
            ns['v16_policy']=self.wrap(ns['V16POL'],'v16_policy',32,'i4',policy,ns['v16_policy'])
            oldteach=ns['v16_teach'];qc=self.wrap(ns['V16TEACH'],'v16_teacher',22,'f8',teacher,oldteach)
            @ns['V16TEACH']
            def teach16(*args):
                if args[2]:return qc(*args)
                try:
                    assert oldteach(*args) and teacher(*args)
                    return 1
                except BaseException:
                    e=traceback.format_exc();self.errors.append(e);print('NATIVE_LATE_QC V16 early teacher',e,flush=True);return 0
            ns['v16_teach']=teach16
        else:
            self.current16=v16.rows=CurrentV16(A);v16.r99_query_count=Counter();v16.r99_connection=None
            from r99_book_connection import ORIGINS
            from lazy_publication import Publication
            self.publication=Publication()
            @ns['V16POL']
            def publish(*args):
                try:
                    assert policy(*args)
                    m,d=args[:2];v16.month=m
                    row=self.current16.publish(d)
                    v16.r99_query_count.update(ORIGINS)
                    self.publication.offer(v16,row)
                    return 1
                except BaseException:
                    e=traceback.format_exc();self.errors.append(e);print('NATIVE_LATE_QC V16 publication',e,flush=True);return 0
            ns['v16_policy']=publish;ns['v16_teach']=teacher
        print('NATIVE_LATE_CONFIG',self.bytes,'read-only parameter bytes; V12/V13 five direct native boundaries, V16 native branch and policy; diagnostic='+str(bool(check)),flush=True)
    def wrap(self,ty,name,n,dtype,fn,ref):
        @ty
        def compare(*args):
            try:
                z=np.empty(n,dtype);assert ref(*args[:-1],z.ctypes.data)==1,name+' reference failed'
                assert fn(*args)==1,name+' native failed'
                t=C.c_int32 if dtype=='i4' else C.c_double
                got=np.ctypeslib.as_array((t*n).from_address(args[-1]))
                a=self.stats.setdefault(name,dict(calls=0,fields=0,exact_discrete=0,max_abs=0.))
                if dtype=='i4':np.testing.assert_array_equal(got,z);a['exact_discrete']+=n
                else:
                    np.testing.assert_array_equal(np.isnan(got),np.isnan(z));np.testing.assert_allclose(got,z,atol=8e-6,rtol=8e-6,equal_nan=True,err_msg=name)
                    finite=np.isfinite(z);a['max_abs']=max(a['max_abs'],float(np.max(abs(got[finite]-z[finite]),initial=0)))
                a['calls']+=1;a['fields']+=n;return 1
            except BaseException:
                e=traceback.format_exc();self.errors.append(e);print('NATIVE_LATE_QC',name,e,flush=True);return 0
        return compare
    def receipt(self):
        names=['v12_policy','v12_teacher','v13_static','v13_policy','v13_teacher','v13_adaptive_teachers','reserved','r62_decisions','r62_teachers','r62_stale','r62_delayed','r62_ticket_peak','v13_ticket_peak','r62_tickets','v13_tickets','r62_delayed_pending']
        d=dict(stats={**{k:int(self.lib.late_stat(i)) for i,k in enumerate(names)},'failures':int(self.lib.late_stat(19))},reference=self.stats,errors=self.errors,parameters_bytes=self.bytes,diagnostic=self.check,current_v12_views=self.current.reads if self.current is not None else None,finite_books={'r62':[int(self.lib.late_book(0,i)) for i in range(7)],'v13':[int(self.lib.late_book(1,i)) for i in range(14)]})
        labels=['policy','early_teacher','final_teacher','nonzero_delta_issued','branch_offer_advances','closed','convergences','anchor_peak','active_peak','delta_peak','anchors','active','deltas','delta_bytes']
        d['v16']={k:int(self.lib.late_v16_stat(i)) for i,k in enumerate(labels)}
        d['v16']['current_publications']=self.current16.count if self.current16 is not None else None
        if self.publication is not None:d['v16']['publication']=self.publication.receipt()
        self.lib.late_close();return d
