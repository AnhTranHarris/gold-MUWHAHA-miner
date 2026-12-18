"""Exact causal H06R4B grid state and bounded independent prefix witness.
Original natural event clock, forced endpoint semantics and 40-coordinate math.
No model weights, labels, order decisions or other specialist states touched.
"""
from collections import Counter
from pathlib import Path
import ast,ctypes as C,hashlib,inspect,textwrap,weakref
import numpy as np

STATS=Counter()
OWNERS=weakref.WeakSet()
P=C.c_void_p;I=C.c_int;U=C.c_uint64
KEYS=('calls','quote_visits','features_emitted','original_quote_visits','original_features_emitted','expired_states','peak_states','maximum_age_ms','resident_states')
LIB=None
def lib():
    global LIB
    if LIB is None:
        LIB=C.CDLL(str(Path(__file__).with_name('_incremental_grid.so')))
        for name,args,ret in (
            ('tl_grid_create',[P],P),('tl_grid_destroy',[P],None),
            ('tl_grid_observe',[P,I,I,I,I,P,P,P],I),
            ('tl_grid_stats',[P,P],I),('tl_grid_witness_start',[P,I,I],I)):
            fn=getattr(LIB,name);fn.argtypes=args;fn.restype=ret
    return LIB
def ptr(a):return a.ctypes.data
def arrays():
    return np.empty((1,64,40),'f4'),np.empty((1,64),'i4'),np.empty((1,64),'i1')
def initialized():
    x,o,g=arrays();x.fill(0);o.fill(-1);g.fill(-1);return x,o,g
def exact(x,y):
    assert len(x)==len(y)
    for a,b in zip(x,y):
        assert a.dtype==b.dtype and a.shape==b.shape
        if a.tobytes()!=b.tobytes():
            np.testing.assert_array_equal(a,b)
            raise AssertionError('non-identical grid bytes')

def combine(out,stats):
    for k,v in stats.items():
        if k in ('peak_states','maximum_age_ms'):out[k]=max(out[k],v)
        else:out[k]+=v

class State:
    def __init__(self,e):
        self.p=lib().tl_grid_create(e)
        if not self.p:raise RuntimeError('grid owner allocation failed')
        self.output=arrays()
        OWNERS.add(self)
    def read(self,trade,f,s,j):
        if not lib().tl_grid_observe(self.p,trade,f,s,j,*map(ptr,self.output)):
            raise RuntimeError(('invalid incremental original frontier',trade,f,s,j))
        return self.output
    def stats(self):
        a=np.empty(len(KEYS),'u8')
        if not lib().tl_grid_stats(self.p,ptr(a)):raise RuntimeError('grid statistics')
        return dict(zip(KEYS,map(int,a)))
    def close(self):
        if self.p:
            combine(STATS,self.stats());lib().tl_grid_destroy(self.p);self.p=None

def witness(q,f,s,j,grid,grid_scan,verify=False):
    assert 0<=f<j<len(q) and q.ndim==1 and q.flags.c_contiguous
    base=lib().tl_grid_witness_start(ptr(q),j+1,f)
    assert 0<=base<=f
    prefix=q[base:j+1]
    e=grid.make(ptr(prefix),len(prefix));assert e
    try:out=grid_scan(e,[f-base],[s],[j-f],False)[:3]
    finally:grid.destroy(e)
    STATS['witness_calls']+=1
    STATS['original_prefix_quote_records_reconstructed']+=j+1
    STATS['bounded_prefix_quote_records_reconstructed']+=len(prefix)
    STATS['witness_quote_records_avoided']+=base
    if verify:
        e=grid.make(ptr(q),j+1);assert e
        try:ref=grid_scan(e,[f],[s],[j-f],False)[:3]
        finally:grid.destroy(e)
        exact(out,ref);STATS['witness_full_prefix_exact']+=1
    return out

def receipt():
    out=Counter(STATS)
    for state in tuple(OWNERS):
        if state.p:combine(out,state.stats())
    return dict(out)

def build_surface(original):
    # Exact original product and clipping, only eliminate the 5 empty group
    # scans for a physical single-event packet. Batch and invalid layouts
    # always retain original source behavior.
    p=Path(original.__code__.co_filename)
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='346a07b10db834ac3e89d33fb1fd841e7011252550b16adcfa295988cd159d39'
    node=next(n for n in ast.parse(p.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='predict')
    loop=next(n for n in node.body if isinstance(n,ast.For));assert ast.unparse(loop.iter)=='range(6)'
    loop.iter=ast.parse('(int(g[0,0]),)',mode='eval').body
    ns=dict(original.__globals__)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(p),'exec'),ns)
    return ns['predict']

def install(verify=False):
    import h06r4b_event_connection as m
    import h06r4d_source as surface
    base=m.HazardEvent
    original=base.observe;src=Path(original.__code__.co_filename)
    assert hashlib.sha256(src.read_bytes()).hexdigest()=='1c561a64e10cbd3098cb23106a0c9d507a0027e3566bd7cfdc706b62dddde027'
    old=textwrap.dedent(inspect.getsource(original))
    a="x=np.zeros((1,64,40),'f4');o=np.full((1,64),-1,'i4');g=np.full((1,64),-1,'i1')\n  assert OBS_GRID.observed_grid(self.e,f,s,j,ptr(x),ptr(o),ptr(g));"
    assert old.count(a)==1
    def read(self,trade,f,s,j):
        state=getattr(self,'_tl_grid_state',None)
        if state is None:self._tl_grid_state=state=State(self.e)
        out=state.read(trade,f,s,j)
        if verify:
            ref=initialized()
            assert m.OBS_GRID.observed_grid(self.e,f,s,j,*map(ptr,ref))
            exact(out,ref);STATS['observed_grid_exact']+=1
        return out
    old=old.replace(a,'x,o,g=_tl_grid_read(self,trade,f,s,j);')
    a="e=grid.make(ptr(self.q),j+1)\n   try:xx,oo,gg,*_=grid_scan(e,[f],[s],[j-f],False)\n   finally:grid.destroy(e)"
    assert old.count(a)==1
    old=old.replace(a,'xx,oo,gg=_tl_grid_witness(self,f,s,j)')
    def check(self,f,s,j):return witness(self.q,f,s,j,m.grid,m.grid_scan,verify)
    g=dict(original.__globals__,_tl_grid_read=read,_tl_grid_witness=check)
    exec(compile(old,'<exact incremental original 4B observation>','exec'),g);base.observe=g['observe']
    close=base.close
    def finish(self):
        state=getattr(self,'_tl_grid_state',None)
        if state:state.close()
        return close(self)
    base.close=finish

    orig=surface.E['predict'];fast=build_surface(orig)
    def predict(d,model,mode):
        x,o,g,*_=d
        if x.shape!=(1,1,40) or o.shape!=(1,1) or g.shape!=(1,1) or x.dtype!=np.dtype('f4') or not 0<=int(g[0,0])<6:
            STATS['surface_fallbacks']+=1;return orig(d,model,mode)
        out=fast(d,model,mode)
        STATS['surface_single_event_predictions']+=1;STATS['surface_empty_group_scans_avoided']+=5
        if verify:exact(out,orig(d,model,mode));STATS['surface_prediction_exact']+=1
        return out
    surface.E['predict']=predict
