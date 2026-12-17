"""Recovered original LN13 geometry, not a replacement LN13/LN14 model.
The new transport uses existing LN native source-frame ordinals and preserved
LN15 same-timestamp grouping. No guessed original decoder, labels, fit or scores.
"""
import ctypes as C
import pathlib
import subprocess
import tempfile
import numpy as np
ROOT=pathlib.Path(__file__).resolve().parent
SRC=ROOT/'recovered_ln13'/'transport.cpp'
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
WIDTH=112

def attach_geometry(q, arrays, cutoff):
    q=np.asarray(q)
    if q.dtype!=QT or not q.flags.c_contiguous or not 0<cutoff<=len(q):
        raise ValueError('LN13 native tape/frontier')
    names=[k for k in arrays if k.startswith('lane_') and k.endswith('_meta')]
    if not names: raise ValueError('LN13 recipient evidence missing')
    frames=[np.asarray(arrays[k]) for k in names]
    if any(v.ndim!=2 or v.shape[1]!=18 for v in frames): raise ValueError('LN13 source metadata')
    meta=np.concatenate(frames,axis=0)
    if len(meta):
        ids=np.unique(meta[:,0]).astype('<i8')
        if np.any(ids<0) or np.any(ids>=cutoff) or np.any(meta[:,0]>meta[:,2]) or np.any(meta[:,2]>=cutoff): raise ValueError('LN13 source frontier')
        if np.any(q['t'][meta[:,0]]!=meta[:,1]): raise ValueError('LN13 timestamp identity')
        if ids[-1]+1>=len(q) or np.any(q['t'][ids+1]==q['t'][ids]): raise ValueError('LN13 incomplete timestamp group')
        out=np.empty((len(ids),WIDTH),'f4')
        with tempfile.TemporaryDirectory(prefix='ln13_geometry_') as d:
            so=pathlib.Path(d)/'geometry.so'
            subprocess.run(['g++','-std=c++17','-O2','-shared','-fPIC',str(SRC),'-o',str(so)],check=True,capture_output=True)
            lib=C.CDLL(str(so));fn=lib.ln13_geometry_read
            fn.argtypes=[C.c_void_p,C.c_int64,C.c_void_p,C.c_int64,C.c_void_p];fn.restype=C.c_int
            rc=fn(q.ctypes.data,cutoff,ids.ctypes.data,len(ids),out.ctypes.data)
            if rc or not np.isfinite(out).all():raise RuntimeError(f'LN13 geometry transport: {rc}')
    else:
        ids=np.empty(0,'i8');out=np.empty((0,WIDTH),'f4')
    for k,v in zip(names,frames):
        arrays[k[:-5]+'_ln13_geometry']=out[np.searchsorted(ids,v[:,0])]
    return dict(source='recovered LN13 Market geometry; native LN15 timestamp transport',width=WIDTH,source_frames=len(ids),recipient_lanes=len(names),deliveries=len(meta),nonempty_lanes=sum(bool(len(v)) for v in frames),original_ln13_learner_recovered=False,original_ln14_recovered=False,fit_called=False,authority_changed=False)
