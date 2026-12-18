"""Persistent native dispatch only for the complete inherited engineering runner.

Native stack is process-local and exact ndarray-only; unsupported calls go back
to original NumPy. Native frozen banks replace old group evaluation at pinned
call sites, not adaptive fits, direction authority, or source labels.
"""
import os,sys,ctypes as C
from pathlib import Path
from collections import Counter
import numpy as np
from . import _dispatch as native
D=Path(__file__).resolve().parent
PARITY=os.getenv('TL_DISPATCH_PARITY')=='1'
STATS=Counter()
ORIGINAL_STACK=np.column_stack
ORIGINAL_CLIP=np.clip
def install_stack():
    native.configure_stack(ORIGINAL_STACK,PARITY)
    np.column_stack=native.column_stack
def install_groups(ns):
    # Reuse the previous pinned call-site adapters, but replace their Python
    # ctypes per-bank bridge and feature-byte memo. No historical inputs stored.
    from speed11 import group_exact as old
    from lightgbm.basic import _LIB
    import lightgbm as lgb
    addrs=tuple(C.cast(getattr(_LIB,n),C.c_void_p).value for n in (
      'LGBM_BoosterPredictForMatSingleRowFastInit','LGBM_BoosterPredictForMatSingleRowFast','LGBM_FastConfigFree'))
    class ResidentGroup:
        def __init__(self,models,name):
            self.models=tuple(models);self.name=name;self.config={}
            self.valid=bool(self.models) and all(type(m) is lgb.Booster and m.num_model_per_iteration()==1 for m in self.models)
            self.nf=self.models[0].num_feature() if self.valid else -1
            self.valid=self.valid and all(m.num_feature()==self.nf for m in self.models)
            self.identity=tuple((m._handle.value,m.best_iteration) for m in self.models) if self.valid else ()
        def original(self,x):
            return ORIGINAL_STACK([m.predict(x,num_threads=1) for m in self.models])
        def __call__(self,x):
            if self.valid and self.identity!=tuple((m._handle.value,m.best_iteration) for m in self.models):
                self.config.clear();self.valid=False
            if not self.valid or type(x) is not np.ndarray or x.shape!=(1,self.nf) or x.dtype.num not in (np.dtype('f4').num,np.dtype('f8').num) or not x.flags.c_contiguous or not x.dtype.isnative or not x.flags.aligned:
                STATS[self.name+'/fallback']+=1;return self.original(x)
            dtype=x.dtype.num
            if dtype not in self.config:self.config[dtype]=native.make_bank(*addrs,self.nf,dtype,self.identity)
            out=native.predict(self.config[dtype],x)
            STATS[self.name]+=1
            if PARITY:
                ref=self.original(x)
                if out.dtype!=ref.dtype or out.shape!=ref.shape or out.tobytes()!=ref.tobytes():raise AssertionError('native model bank '+self.name)
                STATS[self.name+'/parity']+=1
            return out
    old.Group=ResidentGroup
    old.PARITY=PARITY
    old.install(ns)
    return ResidentGroup
def install(ns):
    global native
    mode=os.getenv('TL_DISPATCH_STAGE','both')
    if mode not in ('stack','bank','both','deep','deep_stack'):raise ValueError(mode)
    if mode in ('deep','deep_stack'):
        from . import _deep as native
        native.configure_clip(ORIGINAL_CLIP);np.clip=native.clip
    if mode in ('stack','both','deep','deep_stack'):install_stack()
    if mode in ('bank','both','deep'):install_groups(ns)
def receipt():
    old=sys.modules.get('speed11.group_exact')
    return dict(native=native.stats(),groups=dict(STATS),packet_checks=dict(old.STATS) if old else {},stage=os.getenv('TL_DISPATCH_STAGE','both'))
