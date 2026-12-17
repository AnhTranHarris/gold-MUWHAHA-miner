"""Preserve pinned LightGBM booster and native prediction API; cache
single-row FastConfig where the call is exactly standard num_threads=1."""
import ctypes as C,weakref,os
import numpy as np
def install():
    import lightgbm as lgb
    from lightgbm.basic import _LIB,_safe_call
    old=lgb.Booster.predict
    P=C.c_void_p;I=C.c_int;L=C.c_int64
    init=_LIB.LGBM_BoosterPredictForMatSingleRowFastInit
    run=_LIB.LGBM_BoosterPredictForMatSingleRowFast
    free=_LIB.LGBM_FastConfigFree
    init.argtypes=[P,I,I,I,I,I,C.c_char_p,C.POINTER(P)];init.restype=I
    run.argtypes=[P,P,C.POINTER(L),P];run.restype=I
    free.argtypes=[P];free.restype=I
    class Config:
        def __init__(self,booster,x):
            self.p=P();self.n=booster.num_model_per_iteration()
            _safe_call(init(booster._handle,0,0,booster.best_iteration,0 if x.dtype==np.float32 else 1,x.shape[1],b'num_threads=1',C.byref(self.p)))
        def __del__(self):
            if self.p:free(self.p)
        def predict(self,x):
            out=np.empty(self.n,'f8');n=L()
            _safe_call(run(self.p,P(x.ctypes.data),C.byref(n),P(out.ctypes.data)))
            if n.value!=len(out):raise RuntimeError('LightGBM output width')
            return out
    cache=weakref.WeakKeyDictionary()
    def pred(self,data,*args,**kwargs):
        if (args or kwargs!={'num_threads':1} or type(data) is not np.ndarray or data.ndim!=2 or data.shape!=(1,self.num_feature()) or data.dtype not in (np.dtype('f4'),np.dtype('f8')) or not data.flags.c_contiguous or self.num_model_per_iteration()!=1):
            return old(self,data,*args,**kwargs)
        key=(data.dtype.str,self.best_iteration)
        sub=cache.setdefault(self,{})
        if key not in sub:sub[key]=Config(self,data)
        out=sub[key].predict(data)
        if os.getenv('TL_LGBM_PARITY')=='1':
            np.testing.assert_array_equal(out,old(self,data,*args,**kwargs))
        return out
    lgb.Booster.predict=pred
