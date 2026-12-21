"""Bind only unchanged frozen calibration tables to persistent native finite routes."""
from pathlib import Path
import ctypes as C
import numpy as np,pandas as pd
I=C.c_int;P=C.c_void_p
def thresholds(root,v,md,m):
    d=Path(root)/f'original_v{v}'
    read=lambda name:pd.read_csv(d/f'{name}_{md}.csv')
    a=read('calibration')
    if v==9:
        b=read('adaptive_calibration')
        return np.r_[a[a.month==m].threshold.to_numpy(),b[b.month==m].threshold.to_numpy()]
    if v==10:
        b=read('expanded_calibration');c=read('corrected_calibration')
        return np.r_[a[a.month==m].threshold.to_numpy(),b[b.month==m].threshold.to_numpy(),c[c.month==m][['accuracy_buy','accuracy_sell','cash_buy','cash_sell','admission']].to_numpy().ravel()]
    names=['R45_shape','R45_grammar','R46_analog','R47_disagree','R47_consensus','R48_joint','R48_expanded','R49_adaptive_matched','R49_adaptive_joint']
    q=a[a.month==m].set_index('model').reindex(names)
    return np.r_[q.iloc[:5][['buy_flip','sell_flip']].to_numpy().ravel(),q.iloc[5:9].admission.to_numpy(),q.iloc[7:9].buy_flip.to_numpy()]
class Finite:
    def __init__(self,root,binary):
        self.lib=C.CDLL(str(binary));f=self.lib.finite_threshold
        f.argtypes=[I,I,I,P,I];f.restype=I
        for v,w in ((9,9),(10,19),(11,16)):
            for m in range(1,10):
                for md in (0,1):
                    x=np.ascontiguousarray(thresholds(root,v,md,m),'f8')
                    if len(x)!=w or not f(v,m,md,x.ctypes.data,w):raise RuntimeError('frozen calibration ABI')
    def install(self,ns):
        for v in (9,10,11):
            ty=ns[f'V{v}POL'];ns[f'v{v}_policy']=ty((f'finite{v}',self.lib))
    def receipt(self):
        f=self.lib.finite_work;f.argtypes=[I,I];f.restype=C.c_uint64
        return {f'V{v}':dict(rows=f(v,0),calls=f(v,1),commits=f(v,2),previews=f(v,3)) for v in (9,10,11)}
