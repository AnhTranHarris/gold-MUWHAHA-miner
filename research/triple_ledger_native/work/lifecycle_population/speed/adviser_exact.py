"""Exact common-subexpression elimination for the inherited R99 residual.

Original mathematics: original_r99/run.py::residual.
Compute the same intermediate arrays and same direct BLAS row products,
in the same dtype/order, but share the state-independent matrix solve.
No observations, heads, or reservation states removed.
"""
import numpy as np

def residual_surface(B,W,states,records,targets,prior_inverse):
    # Keep the original f32 x @ W base and f64 correction, not a batched
    # matrix multiply (which could change floating-point reduction order).
    if not len(records):
        return np.stack([np.asarray(x@W,dtype='f8') for x in states])
    z=np.asarray(B[records],dtype='f8')
    wf=np.asarray(W,dtype='f8')
    a=z@prior_inverse
    k=a@z.T
    k.flat[::len(k)+1]+=1.
    corr=np.linalg.solve(k,np.asarray(targets,dtype='f8')-z@wf)
    return np.stack([np.asarray(x@W,dtype='f8')+(a@np.asarray(x,dtype='f8'))@corr for x in states])
