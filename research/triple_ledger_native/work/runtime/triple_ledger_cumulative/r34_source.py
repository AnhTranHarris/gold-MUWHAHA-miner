import ast
from pathlib import Path
import numpy as np
from numba import njit

def original_functions(path,names):
    nodes=[n for n in ast.parse(Path(path).read_text()).body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert set(n.name for n in nodes)==set(names)
    scope={'np':np,'njit':njit}; exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),scope);return scope

def target(x):return np.maximum(10,np.nan_to_num((x[...,213]+x[...,218])/2,nan=10)).astype('i4')

def mem_args(q,d,x,meta,features,labels,exits):
    n=len(meta);f=meta[:,1].astype('i4');k=meta[:,2].astype('i4');t=q['t'][f];dt=q['t'][meta[:,0]];c=meta[:,4].astype('i4');g=meta[:,5].astype('i4');y=labels[:,:24].reshape(n,2,12);net=labels[:,24:];dur=np.where(exits>=0,q['t'][np.maximum(exits,0)]-t[:,None],-1)
    return (np.r_[t,q['t'][d]],np.r_[dt,q['t'][d]],np.r_[f,d+1].astype('i4'),np.r_[k,0].astype('i4'),np.r_[c,0].astype('i4'),np.r_[g,0].astype('i4'),np.ascontiguousarray(np.vstack((features,x[:228])),dtype='f4'),np.ascontiguousarray(np.concatenate((y,np.full((1,2,12),np.nan,'f4')))),np.ascontiguousarray(np.vstack((net,np.full((1,2),np.nan,'f4')))),np.ascontiguousarray(np.vstack((dur,np.full((1,2),-1,'i8')))))
