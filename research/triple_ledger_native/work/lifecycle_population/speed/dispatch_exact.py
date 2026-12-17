"""Optional low-overhead dispatch for dense frozen NumPy/sklearn inference.
Unsupported input types/configurations use the original library interface.
"""
import ctypes as C
from functools import lru_cache
import numpy as np
import os

@lru_cache(maxsize=2048)
def _layout(dtype,n):
    d=np.dtype(dtype)
    return d,C.c_char*(d.itemsize*n)

def arr(p,dtype,n):
    d,typ=_layout(dtype,n)
    return np.frombuffer(typ.from_address(p),d,count=n)

def install_scaler():
    from sklearn import get_config
    from sklearn.preprocessing import StandardScaler
    old=StandardScaler.transform
    def fast(self,X,copy=None):
        # Exact original dense operation; require normal ndarray output and
        # the fully fitted original model domain. All other cases fallback.
        if (type(self) is not StandardScaler or type(X) is not np.ndarray
          or X.ndim!=2 or not len(X) or X.dtype not in (np.dtype('f4'),np.dtype('f8'))
          or not X.flags.c_contiguous or not (self.copy if copy is None else copy)
          or X.shape[1]!=getattr(self,'n_features_in_',-1)
          or hasattr(self,'feature_names_in_')
          or getattr(self,'_sklearn_output_config',{}).get('transform','default')!='default'
          or get_config()['transform_output']!='default' or not np.isfinite(X).all()
          or (self.with_mean and getattr(self,'mean_',None) is None)
          or (self.with_std and getattr(self,'scale_',None) is None)):
            return old(self,X,copy=copy)
        out=X.copy()
        if self.with_mean:out-=self.mean_.astype(X.dtype,copy=False)
        if self.with_std:out/=self.scale_.astype(X.dtype,copy=False)
        if os.getenv('TL_SCALER_PARITY')=='1':
            ref=old(self,X,copy=copy)
            if out.tobytes()!=ref.tobytes():raise RuntimeError('StandardScaler parity')
        return out
    StandardScaler.transform=fast
