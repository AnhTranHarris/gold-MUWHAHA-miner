"""Install frozen native source event owners; compare each field only in QC mode."""
import ctypes as C
import os, traceback
from pathlib import Path
import numpy as np
P=C.c_void_p;I=C.c_int
class EarlySource:
    def __init__(self,resident,ns,check):
        self.check=bool(check);self.A=A=C.CDLL(str(Path(__file__).resolve().parent/'owner.so'))
        self.refs=[];self.stats={};self.errors=[];self.owners=[]
        A.early_bind.argtypes=[P]*5;A.early_bind.restype=I
        A.early_events.argtypes=[I,I]+[P]*6;A.early_events.restype=I
        A.early_stat.argtypes=[I];A.early_stat.restype=C.c_uint64
        v=ns['v4'];ev=ns['ev11']
        names=('R1','R2','R3','R4','R5A','R5B','R5B_imitation','R5B_native','R5A_calibrated','R5C','R5D','reference_path','reference_economic','native_path','native_economic','R5E_coop','R5E_mixed','R5E_parent','Fusion_positive','Fusion_economic','Fusion_persistent')
        assert v.names==names and v.comp_names==('Economic_opportunity','Competing_opportunity','Competing_certainty','Competing_persistence','Ordinal_control')
        def buf(a,dtype,shape):
            z=np.ascontiguousarray(a,dtype=dtype);assert z.shape==shape
            self.refs.append(z);return z.ctypes.data
        def tree(t):return resident.id(t,'f4',0,t.best_iteration if t.best_iteration>0 else -1)
        libs=list((Path(np.__file__).resolve().parent.parent/'numpy.libs').glob('*openblas*.so'));assert len(libs)==1
        self.blas=C.CDLL(str(libs[0]));ptr=lambda f:C.cast(f,P)
        th=[list(v.cal['thresholds'][k].values()) for k in names]+[list(v.comp_cal['thresholds'][k].values()) for k in v.comp_names]
        ok=A.early_bind(ptr(resident.lib.bank_predict),ptr(self.blas.scipy_cblas_sgemv64_),buf([tree(t) for row in ns['models'] for t in row],'i4',(4,)),buf(th,'f8',(26,4)),buf(v.weights,'f8',(17,131)),buf(v.bias,'f8',(17,)))
        assert ok,'native V4 coefficient authority mismatch'
        for m in range(1,10):
            heads=buf([tree(t) for t in ev.H[m]],'i4',(7,)) if m>1 else None
            for mode in range(2):
                args=[]
                if m>1:
                    wa,wv=ev.W[mode,m];p=ev.P[mode,m]
                    args=[buf(wa,'f4',(2,65,3)),buf(wv,'f4',(65,2)),buf(p['cut'],'f8',(2,)),buf(p['lookup'],'i4',(18,))]
                else:args=[None]*4
                assert A.early_events(m,mode,heads,*args,buf(ev.th[mode,m],'f8',(12,))),('event bank',m,mode)
        specs=[('v4_cb','V4CB','early_v4',329,'f4',np.r_[190:211,211:221:2,221:325,325,328]),('ev_cb','EVCB','early_event',131,'f8',np.array([71+30*k+j for k in range(2) for j in (10,12,14,28,29)]))]
        for name,ty,symbol,width,dtype,disc in specs:
            fn=ns[ty]((symbol,A));self.owners.append(fn)
            if check:ns[name]=self.wrap(ns[ty],name,fn,ns[name],width,dtype,disc)
            else:ns[name]=fn
        # V1 raw history is unconditionally unauthorized. Normal path doesn't
        # even bind a Python oracle or grade callback; only packet QC does.
        ns['history']=ns['H']()
        if not check:
            ns['oracle']=ns['O']();ns['grade']=ns['G']()
        # C++ owns its immutable copy. Do not retain Python temporary pack arrays.
        self.refs.clear()
        print('NATIVE_EARLY_SOURCE V4 329 fields, V11 event 131 fields, 17 independent V4 heads, 7 V11 trees and 2 mode projections; check='+str(self.check),flush=True)
    def wrap(self,ty,name,fn,ref,n,dtype,disc):
        @ty
        def call(*args):
            try:
                r=np.empty(n,dtype);assert ref(*args[:-1],r.ctypes.data),name+' reference'
                assert fn(*args),name+' native'
                g=np.ctypeslib.as_array(((C.c_float if dtype=='f4' else C.c_double)*n).from_address(args[-1]))
                np.testing.assert_array_equal(g[disc],r[disc],err_msg=name+' exact gates')
                np.testing.assert_allclose(g,r,rtol=5e-6,atol=5e-6,equal_nan=True,err_msg=name+' packet')
                s=self.stats.setdefault(name,{'calls':0,'fields':0,'discrete':0,'max_abs':0.0,'exact_fields':0})
                s['calls']+=1;s['fields']+=n;s['discrete']+=len(disc);mask=np.isfinite(r)
                s['max_abs']=max(s['max_abs'],float(np.max(np.abs(g[mask]-r[mask]),initial=0.)))
                s['exact_fields']+=int(np.count_nonzero((g==r)|(np.isnan(g)&np.isnan(r))))
                return 1
            except BaseException:
                err=traceback.format_exc();self.errors.append(err);print('EARLY_SOURCE_QC',name,err,flush=True);return 0
        return call
    def receipt(self):
        names=('v4_packets','v11_event_packets','v4_resident_r1_requests','v4_unique_probability_heads','v11_resident_tree_requests','v11_shared_basis','v11_mode_projections','v11_contexts')
        return {'counts':{k:int(self.A.early_stat(i)) for i,k in enumerate(names)},'reference':self.stats,'errors':self.errors,'check':self.check,'normal_python_boundaries':0 if not self.check else None}
