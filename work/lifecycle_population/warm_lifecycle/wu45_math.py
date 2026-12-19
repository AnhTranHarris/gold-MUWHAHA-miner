"""Whole-stage native arithmetic backend, exact original independent banks.
The inherited packet state and routing remain on their existing owners."""
from pathlib import Path
import ctypes as C
import os
import numpy as np
from . import _wu45_math as engine
_path=next((Path(np.__file__).resolve().parent.parent/'numpy.libs').glob('*openblas64*'))
_blas=C.CDLL(str(_path))
engine.configure(np.tanh,np.cos,np.sin)
engine.bind_math(*(C.cast(getattr(_blas,n),C.c_void_p).value for n in ('scipy_cblas_sgemv64_','scipy_cblas_sdot64_')),os.getenv('TL_WU45_MATH_VERIFY')=='1')
def transform(source):
    import ast
    class Products(ast.NodeTransformer):
        def visit_BinOp(self,node):
            node=self.generic_visit(node)
            if isinstance(node.op,ast.MatMult):
                return ast.copy_location(ast.Call(func=ast.Name(id="_tl_wu45_matmul",ctx=ast.Load()),args=[node.left,node.right],keywords=[]),node)
            return node
    return ast.fix_missing_locations(Products().visit(ast.parse(source)))
def install():
    from native_packets import fast
    if getattr(fast.native_call,'_wu45_backend',False):return
    previous=fast.native_call
    def dispatch(fn,owner,*args):
        dest=getattr(owner,'_tl_packet_dest',None)
        if fn is fast.native.v19:return engine.v19(*args,dest)
        if fn is fast.native.v20:return engine.v20(*args,dest)
        return previous(fn,owner,*args)
    dispatch._wu45_backend=True
    fast.native_call=dispatch
def receipt():
    return dict(packets=engine.stats(),math=engine.math_stats())
