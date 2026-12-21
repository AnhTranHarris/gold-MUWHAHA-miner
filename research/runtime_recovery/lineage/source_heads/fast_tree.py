"""Direct scalar calls to the existing resident native LightGBM bank.
Only immutable handles are retained in this adapter; it allocates no duplicate
native configurations, model archive or per-event historical state.
"""
import ctypes as C
import numpy as np
class FastTrees:
    def __init__(self,check=False):
        self.check=check;self.ids={};self.calls=0;self.checked=0
    def predict(self,model,x):
        from resident_bridge import ACTIVE
        if ACTIVE is None:raise RuntimeError('resident tree owner not installed')
        if x.shape[0]!=1 or x.dtype!=np.float32:raise RuntimeError('scalar tree input ABI')
        x=np.ascontiguousarray(x);key=id(model);idx=self.ids.get(key)
        if idx is None:
            if model.num_feature()!=x.shape[1] or model.num_model_per_iteration()!=1:raise RuntimeError('scalar tree model ABI')
            n=model.best_iteration if model.best_iteration>0 else -1
            idx=self.ids[key]=ACTIVE.id(model,x.dtype,0,n)
        out=C.c_double()
        if not ACTIVE.lib.bank_predict(idx,x.ctypes.data,C.byref(out)):raise RuntimeError('resident scalar tree rejected')
        self.calls+=1
        if self.check:
            ref=ACTIVE.old(model,x,num_threads=1)
            if out.value!=ref[0]:raise RuntimeError(f'resident tree mismatch {out.value} != {ref[0]}')
            self.checked+=1
        return out.value
