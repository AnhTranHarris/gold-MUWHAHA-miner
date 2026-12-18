"""Narrow, source-pinned reuse of pure input geometry and frozen cohort offsets.

Scope one current static callback: keep basis owner alive, never store historical
quotes or predicted scores. Separate heads remain completely independent.
Immutable book caches are model configuration, not an expanding trade ledger.
"""
from collections import Counter
from contextvars import ContextVar
from pathlib import Path
import ctypes as C
import ast
import types
import hashlib
import os
import numpy as np

STATS=Counter()
ROOT=Path(__file__).resolve().parent
LIB=C.CDLL(str(ROOT/'_state_packet.so'))
PACK=LIB.tl_v17_state_packet
PACK.argtypes=[C.c_void_p,C.c_void_p];PACK.restype=C.c_int
V17_PIN='ef2b7a9bf81dfff9e3ca704024ff8f277edf22ba30fab15dd4121c80abc65843'
V15_PIN='b054d23f7a76e033cb7c80eec64004f32e455956a1b0d46277dbe4fd1dbf6157'


def pin(fn, expected):
    actual=hashlib.sha256(Path(fn.__code__.co_filename).read_bytes()).hexdigest()
    if actual!=expected:raise RuntimeError('unqualified state reuse source '+fn.__name__)


def exact(a,b,label):
    if a.shape!=b.shape or a.dtype!=b.dtype or a.tobytes()!=b.tobytes():
        raise AssertionError(label)


def packet(b):
    out=np.empty((7,269),'f4')
    if PACK(b.ctypes.data,out.ctypes.data)!=1:raise RuntimeError('state packet ABI')
    return out


def install_v17(v, verify=False):
    old=v.static;parent=v.pred;scope=parent.__globals__;original=scope['statefeat']
    pin(original,V17_PIN)
    pin(parent,V17_PIN)
    score_enabled=os.getenv('TL_V17_SCORE_REUSE')=='1'
    if score_enabled:
        from .v17_score_reuse import packet as score_packet
    context=ContextVar('v17_current_event',default=None)
    def state_rows(b):
        cache=context.get()
        if (cache is None or type(b) is not np.ndarray or b.shape!=(1,211)
            or b.dtype!=np.dtype('f4') or not b.flags.c_contiguous
            or not b.flags.aligned):
            STATS['v17_fallback']+=1
            return tuple(original(b,st) for st in range(7))
        # Only stable, equal basis memory within the same synchronous callback.
        # Parent supplies separate BUY and SELL slices of one geometry array.
        key=(b.ctypes.data,b.shape,b.strides)
        value=cache.get(key)
        if value is None:
            if len(cache)>=2:
                STATS['v17_fallback']+=1
                return tuple(original(b,st) for st in range(7))
            design=packet(b);rows=design.reshape(7,1,269) if score_enabled else tuple(design[i:i+1] for i in range(7))
            value=(b,rows)
            cache[key]=value
            STATS['v17_native_side_packets']+=1
            STATS['v17_design_rows_built']+=7
            if verify:
                for i,row in enumerate(rows):
                    exact(row,original(b,i),'V17 native state design')
                    STATS['v17_designs_verified']+=1
        else:
            STATS['v17_packet_hits']+=1
        STATS['v17_state_requests']+=7
        return value[1]
    # Reconstruct the exact current frozen function before applying one
    # loop-invariant hoist. Keep its global scope so the previously qualified
    # native geometry adapter still supplies the original side bases.
    path=Path(parent.__code__.co_filename)
    node=next(n for n in ast.parse(path.read_text()).body
              if isinstance(n,ast.FunctionDef) and n.name=='predict')
    loop=next(n for n in node.body if isinstance(n,ast.For))
    cut=next(i for i,n in enumerate(loop.body) if isinstance(n,ast.For))
    loop.body=ast.parse('\n'.join(f'{x}=H[f"{k}{{s}}"]' for x,k in
               {'W':'struct','Ac':'actual','Vi':'virtual','G':'value'}.items())).body+loop.body[cut:]
    node.body=[n for n in node.body if not (isinstance(n,ast.Expr) and isinstance(n.value,ast.Call)
               and isinstance(n.value.func,ast.Attribute) and n.value.func.attr=='savez_compressed')]
    def compile_node():
        tmp={}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(path),'exec'),tmp)
        return tmp['predict'].__code__
    baseline=compile_node()
    assert all(getattr(baseline,k)==getattr(parent.__code__,k) for k in
               ('co_code','co_consts','co_names','co_varnames')), 'unqualified frozen V17 predict'
    chunk=next(n for n in loop.body if isinstance(n,ast.For))
    st=next(n for n in chunk.body if isinstance(n,ast.For))
    targets=[n for n in ast.walk(st) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)
             and n.func.id=='statefeat']
    assert len(targets)==1 and ast.unparse(targets[0])=='statefeat(B, st)'
    class Hoist(ast.NodeTransformer):
        def visit_Call(self,n):
            if n is targets[0]:
                return ast.copy_location(ast.parse('_tl_rows[st]',mode='eval').body,n)
            return self.generic_visit(n)
    Hoist().visit(st)
    if score_enabled:
        i=next(i for i,n in enumerate(chunk.body) if isinstance(n,ast.Assign)
               and ast.unparse(n.targets[0])=='corr[ix, s]')
        assert [ast.unparse(x.targets[0]) for x in chunk.body[i:-1]]==['corr[ix, s]','quality','sc[0, ix, :, s]']
        assert chunk.body[-1] is st
        original_tail=chunk.body[i:]
        dispatch=ast.parse('''
_tl_rows=_tl_state_rows(B)
_tl_result=_tl_score_packet(_tl_rows,G,g,ac,vi,rt)
if _tl_result is not None:
    sc[:,ix,:,s]=_tl_result[:21].reshape(3,1,7)
    corr[ix,s]=_tl_result[21]
else:
    pass
''').body
        dispatch[-1].orelse=original_tail
        chunk.body[i:]=dispatch
        if '_tl_score_packet' in scope:raise RuntimeError('score packet installed twice')
        scope['_tl_score_packet']=score_packet
    else:
        chunk.body.insert(chunk.body.index(st),ast.copy_location(ast.parse('_tl_rows=_tl_state_rows(B)').body[0],st))
    if '_tl_state_rows' in scope:raise RuntimeError('state packet installed twice')
    scope['_tl_state_rows']=state_rows
    fast=types.FunctionType(compile_node(),scope,parent.__name__)
    v.pred=fast
    def static(*args,**kwargs):
        token=context.set({})
        try:
            ans=old(*args,**kwargs)
            STATS['v17_static_events']+=1
        finally:
            context.reset(token)
        if verify:
            # Parent geometry, original per-state feature function and original
            # independent frozen schedule heads for the whole packet oracle.
            v.pred=parent
            try:ref=old(*args,**kwargs)
            finally:v.pred=fast
            exact(ans,ref,'V17 entire static field packet')
            STATS['v17_full_packets_verified']+=1
        return ans
    v.static=static


def offsets(H):
    # Exact original V15 adjust arithmetic; precompute only the immutable cohort
    # offset, never the live prediction. Keep float64 until the original in-place
    # float32 addition, preserving NumPy's promotion and rounding.
    d=np.sum(H[-3:],axis=0)
    result=[]
    for s in (0,1):
        n,w,c,nv,v,vg=d[s].T
        p0=(w.sum()+1)/(n.sum()+2);c0=c.sum()/max(1,n.sum());v0=v.sum()/max(1,nv.sum())
        a0=(w+250*p0)/(n+250)-p0;a1=(c+250*c0)/(n+250)-c0;b=(v+500*v0)/(nv+500)-v0
        result.append(np.clip(.12*a0+.04*np.tanh(a1)+.06*b,-.045,.045))
    return np.stack(result)


def install_v15(v,verify=False):
    original=v.s['adjust'];pin(original,V15_PIN)
    banks={}
    # Source loads historical npz arrays as independent owning buffers. They
    # are frozen once for this model owner; dynamic or replaced banks fall back.
    for key,H in v.cohort.items():
        if H and all(type(x) is np.ndarray and x.shape==(2,108,6)
                     and x.dtype==np.dtype('f8') and x.flags.owndata for x in H):
            for x in H:x.flags.writeable=False
            d=offsets(H);d.flags.writeable=False
            banks[key]=(tuple(H),d)
            STATS['v15_frozen_books']+=1
    def adjust(m,mode,a,x,z,pr,groups):
        H=v.cohort[mode,m];bank=banks.get((mode,m))
        if not H:return pr.copy()
        if (bank is None or len(bank[0])!=len(H) or
            any(b is not h or h.flags.writeable for b,h in zip(bank[0],H)) or
            groups.shape!=(len(pr),2) or groups.dtype!=np.dtype('i4') or
            np.any(groups<0) or np.any(groups>=108)):
            STATS['v15_fallback']+=1
            return original(a,x,z,pr,H)
        out=pr.copy();d=bank[1]
        for s in (0,1):out[:,s]+=d[s,groups[:,s]]
        STATS['v15_adjustments']+=1;STATS['v15_existing_group_uses']+=2
        if verify:
            exact(out,original(a,x,z,pr,H),'V15 independent cohort adjustment')
            STATS['v15_adjustments_verified']+=1
        return out
    v._tl_cohort_adjust=adjust


def install(ns):
    verify=os.getenv('TL_STATE_REUSE_VERIFY')=='1'
    install_v17(ns['v17'],verify)
    install_v15(ns['v15'],verify)
    return STATS

H06R4B_PIN='fd0098540b09cb52719ccba72a155394cca7063cbec3fa36085b29b9856ae52c'
H06R4A_BASIS_PIN='f64db98b1c680a4c8088ae36b61b99264579b0ab39f9b28b776e1a8b10d983a4'


def install_hazard_prediction(verify=False):
    """A single observed event occupies one of six groups. Never evaluate
    empty model inputs; retain different cost/reanchor geometry and heads."""
    from h06r4b_source import B
    original=B['predict'];pin(original,H06R4B_PIN)
    pin(original.__globals__['a'].basis,H06R4A_BASIS_PIN)
    path=Path(original.__code__.co_filename)
    node=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='predict')
    block=next(n for n in node.body if isinstance(n,ast.For))
    assert ast.unparse(block.iter)=='range(6)'
    def compile_node():
        tmp={}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(path),'exec'),tmp)
        return tmp['predict'].__code__
    code=compile_node()
    assert all(getattr(code,k)==getattr(original.__code__,k) for k in
               ('co_code','co_consts','co_names','co_varnames')), 'unqualified H06R4B predict'
    block.iter=ast.copy_location(ast.parse('(int(g[0,0]),)',mode='eval').body,block.iter)
    fast=types.FunctionType(compile_node(),original.__globals__,original.__name__)
    def predict(d,co,mode):
        x,o,g,*_=d
        width=45 if mode=='cost' else 157
        if (mode not in ('cost','reanchor') or x.shape!=(1,1,40)
            or o.shape!=(1,1) or g.shape!=(1,1) or x.dtype!=np.dtype('f4')
            or g.dtype.kind not in 'iu' or not 0<=int(g[0,0])<6
            or type(co) is not np.ndarray or co.shape!=(6,width,31) or co.dtype!=np.dtype('f4')):
            STATS['hazard_prediction_fallback']+=1
            return original(d,co,mode)
        out=fast(d,co,mode)
        STATS['hazard_single_group_predictions']+=1
        STATS['hazard_empty_group_calls_avoided']+=5
        if verify:
            ref=original(d,co,mode)
            for x,y in zip(out,ref):
                exact(x,y,'H06R4B active group prediction')
                STATS['hazard_prediction_fields_verified']+=x.size
            STATS['hazard_predictions_verified']+=1
        return out
    B['predict']=predict
    return original,predict
