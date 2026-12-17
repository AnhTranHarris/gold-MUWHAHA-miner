"""Compute the original requested V16 mature teacher row, without
rebuilding branch outputs the caller will immediately discard.
"""
import inspect,textwrap,os,ctypes as C
import numpy as np
from book_counter import lib
P=C.c_void_p;I=C.c_int
fn=lib.tl_v16_row;fn.argtypes=[I,I]+[P]*8;fn.restype=I
def row(dt,t,p,mask,score,th,y,j):
    a=[np.ascontiguousarray(x,d) for x,d in zip((dt,t,p,mask,score,th,y),('i8','i8','i1','i4','f4','f8','i4'))]
    n=len(dt)
    if [v.shape for v in a]!=[(n,),(n,),(n,),(n,2),(n,7,2),(2,),(n,5)]:raise ValueError('V16 row shape')
    out=np.empty(11,'f4')
    if not fn(n,j,*[v.ctypes.data for v in a],out.ctypes.data):raise ValueError('V16 row index')
    # Original np.column_stack of float32 fixed/policy and int32 states
    # promotes all columns to float64.
    return out.astype('f8')
def install():
    from v16_source import OriginalV16
    def branch_row(self,m,a,Z,mode,j):
        p=np.ascontiguousarray(a['p'][:,mode],'i1');n=len(p)
        z=Z[:,618+86*mode:704+86*mode].astype('f4');sc=np.ascontiguousarray(z[:,2:58].reshape(n,4,7,2)[:,2]);th=self.th[mode,m][9].copy()
        if self.fb[mode,m][9]:sc.fill(0);th[:]=np.inf
        result=row(a['dt'],a['t'],p,a['mask'],sc,th,a['y'],j)
        if os.getenv('TL_V16_ROW_PARITY')=='1':
            ref=self.branch(m,a,Z,mode)[j]
            if result.tobytes()!=ref.tobytes():raise RuntimeError('V16 teacher row parity')
        return result
    OriginalV16._exact_branch_row=branch_row
    old=OriginalV16.teach;s=textwrap.dedent(inspect.getsource(old))
    a='self.branch(m,a,Z,mode)[j]';assert s.count(a)==1
    scope=dict(old.__globals__);exec(compile(s.replace(a,'self._exact_branch_row(m,a,Z,mode,j)'),'<exact V16 teacher row>','exec'),scope);OriginalV16.teach=scope['teach']
