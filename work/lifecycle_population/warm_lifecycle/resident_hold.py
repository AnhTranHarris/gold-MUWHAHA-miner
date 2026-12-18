"""Reuse the original, validated 4R input and feature buffers.
The trace owner already has its immutable, SHA-validated source arrays.
No extra monthly trace, market rows, future labels or forecast state retained.
The existing model products and independent recipient messages stay intact.
"""
from collections import Counter
from collections.abc import Mapping
from contextlib import nullcontext
import ast
import inspect
from pathlib import Path
import textwrap
import numpy as np
STATS=Counter()

def original_tree(fn):
    return ast.parse(textwrap.dedent(inspect.getsource(fn))).body[0]

def compile_fn(node,namespace,filename):
    ns=dict(namespace)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),filename,'exec'),ns)
    return ns[node.name]

def build_trace(original,source_path,*,native=False):
    # The existing native_trace is AST-derived from the original source trace.
    # Reproduce exactly its selected-side assertion adaptation.
    node=next(x for x in ast.parse(Path(source_path).read_text()).body
              if isinstance(x,ast.FunctionDef) and x.name=='trace')
    node.name='native_trace'
    a=next(x for x in ast.walk(node) if isinstance(x,ast.Assert))
    assert isinstance(a.test,ast.BoolOp) and len(a.test.values)==2
    a.test=a.test.values[0]
    node.args.args.append(ast.arg(arg='_resident_source'))
    outer=node.body[2]
    assert isinstance(outer,ast.With) and len(outer.items)==1
    assert ast.unparse(outer.items[0].optional_vars)=='t'
    # Only replace the *outer* trace archive; do not substitute weights,
    # projections, selected source or eventual labels. No global np.load hook.
    outer.items[0].context_expr=ast.Call(ast.Name('_resident_arrays',ast.Load()),
        [ast.Name('_resident_source',ast.Load()),ast.Name('m',ast.Load())],[])
    def resident_arrays(source,month):
        assert source.month==month and source.z is not None
        STATS['resident_trace_archive_reads_avoided']+=1
        return nullcontext(source.z)
    # Active-source branch also reopened two unchanged model files on every
    # callback. Keep exactly the required immutable weights in their source
    # owner (at most two files per decision month, no market observation).
    from types import MappingProxyType
    def resident_heads(source,month,path):
        assert source.month==month
        path=Path(path)
        allowed={f'heads_1_{month}.npz':('projection','phase'),
                 f'policy_heads_1_{month}.npz':tuple(f'{k}{side}' for side in (0,1) for k in ('direct','actual','virtual'))}
        assert path.name in allowed
        bank=getattr(source,'_tl_resident_4r_heads',None)
        if bank is None:bank={};source._tl_resident_4r_heads=bank
        if path not in bank:
            with np.load(path,allow_pickle=False) as w:
                arrays={k:w[k] for k in allowed[path.name]}
            for v in arrays.values():v.setflags(write=False)
            bank[path]=MappingProxyType(arrays)
            assert len(bank)<=2
            STATS['frozen_head_archives_loaded']+=1
            STATS['resident_frozen_head_bytes']+=sum(v.nbytes for v in arrays.values())
        else:STATS['frozen_head_archive_reads_avoided']+=1
        return nullcontext(bank[path])
    n=0
    for child in ast.walk(outer):
        if isinstance(child,ast.With) and child is not outer:
            item=child.items[0]
            assert ast.unparse(item.optional_vars)=='w' and ast.unparse(item.context_expr.func)=='np.load'
            item.context_expr=ast.Call(ast.Name('_resident_heads',ast.Load()),
                [ast.Name('_resident_source',ast.Load()),ast.Name('m',ast.Load()),item.context_expr.args[0]],[])
            n+=1
    assert n==2
    ns=dict(original.__globals__,_resident_arrays=resident_arrays,_resident_heads=resident_heads)
    if native:ns['rawproj']=build_projection(original.__globals__['rawproj'])
    candidate=compile_fn(node,ns,'<4R resident original trace>')
    return candidate

def build_projection(original,verify=False):
    import ctypes as C
    lib=C.CDLL(str(Path(__file__).with_name('_resident_projection.so')))
    fn=lib.tl_4r_project;P=C.c_void_p;I=C.c_int
    fn.argtypes=[P,I,P,I,P];fn.restype=I
    qt=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
    def project(q,ds):
        if q.ndim!=1 or q.dtype!=qt or not q.flags.c_contiguous or not q.flags.aligned or q.ctypes.data%8 or len(q)>2**31-1:
            STATS['projection_fallbacks']+=1;return original(q,ds)
        ds=np.ascontiguousarray(ds,'i4')
        if ds.ndim!=1 or len(ds)>2**31-1:
            STATS['projection_fallbacks']+=1;return original(q,ds)
        out=np.empty((len(ds),140),'f4')
        if not fn(q.ctypes.data,len(q),ds.ctypes.data,len(ds),out.ctypes.data):
            raise ValueError('4R projection invalid received frontier')
        STATS['native_projection_calls']+=1
        STATS['native_projection_coordinates']+=out.size
        STATS['original_quote_records_copied_avoided']+=len(q)
        if verify:
            same(out,original(q,ds));STATS['exact_native_projection_calls_compared']+=1
        return out
    return project

def build_policy(original):
    node=original_tree(original)
    assert ast.unparse(node.body[0])=='X = feats(z, mode, ap, sp)'
    node.args.args.append(ast.arg(arg='X'))
    del node.body[0]
    return compile_fn(node,original.__globals__,'<4R original policy on prepared features>')

def same(a,b):
    if isinstance(a,np.ndarray):
        assert isinstance(b,np.ndarray) and a.shape==b.shape and a.dtype==b.dtype
        # array_equal handles NaN; otherwise compare exact raw bits including signed zero.
        if a.tobytes()!=b.tobytes():np.testing.assert_array_equal(a,b);assert a.tobytes()==b.tobytes()
    elif isinstance(a,Mapping):
        assert isinstance(b,Mapping) and tuple(a)==tuple(b)
        for k,v in a.items():same(v,b[k])
    elif isinstance(a,(tuple,list)):
        assert type(a)==type(b) and len(a)==len(b)
        for x,y in zip(a,b):same(x,y)
    else:assert a==b,(a,b)

def install(verify=False):
    from h06r4r_pretraining import R,R4
    from h06r4r_observed_consumer import ObservedDispatch
    from h06r4r_complete_calibration import _ORIGINAL
    original=ObservedDispatch.observed
    import os
    trace=build_trace(R['native_trace'],R4/'run.py',native=os.getenv('TL_RESIDENT_HOLD_NATIVE')=='1')
    policy=build_policy(_ORIGINAL['policy'])
    def call_trace(q,z,m,source):
        r=trace(q,z,m,source)
        STATS['trace_events']+=1
        return r
    def features(z,mode,ap,sp):
        x=_ORIGINAL['feats'](z,mode,ap,sp)
        STATS['original_duplicate_feature_builds_avoided']+=1
        STATS['original_duplicate_feature_coordinates_avoided']+=x.size
        return x
    node=original_tree(original)
    src=ast.unparse(node)
    a="R['native_trace'](q, dict(z, ix=ix), self.source.month)"
    b="_resident_trace(q, dict(z, ix=ix), self.source.month, trace)"
    assert src.count(a)==1;src=src.replace(a,b)
    a="sc = _ORIGINAL['policy'](z, mode, ap, sp, models.get(mode, {}))"
    b="prepared = _resident_features(z, mode, ap, sp)\n            sc = _resident_policy(z, mode, ap, sp, models.get(mode, {}), prepared)"
    assert src.count(a)==1;src=src.replace(a,b)
    a="features=ro(_ORIGINAL['feats'](z, mode, ap, sp))"
    assert src.count(a)==1;src=src.replace(a,"features=ro(prepared)")
    candidate=compile_fn(ast.parse(src).body[0],dict(original.__globals__,_resident_trace=call_trace,
                        _resident_features=features,_resident_policy=policy),'<4R original observed cooperative inference>')
    def observed(self,*a,**kw):
        result=candidate(self,*a,**kw)
        STATS['observed_calls']+=1
        if verify:
            expected=original(self,*a,**kw)
            same(result,expected)
            STATS['exact_observed_calls_compared']+=1
        return result
    ObservedDispatch.observed=observed
