"""Canonical research-only HFT07 arithmetic, with unchanged frozen heads.

The live HFT callbacks keep their original BLAS arithmetic. Only virtual
menu publication uses fixed-size zero-padded work tiles. Padding contributes
no market observations and its output is discarded before any calibration.
"""
from collections import Counter
from contextlib import contextmanager
import ast,inspect,threading,textwrap
import numpy as np
STATS=Counter()
LOCK=threading.RLock()
TILE=64

def matmul(x,w):
    x=np.ascontiguousarray(x,dtype=np.float32)
    w=np.ascontiguousarray(w,dtype=np.float32)
    if x.ndim!=2 or w.ndim not in (1,2) or x.shape[1]!=len(w):
        raise ValueError("HFT07 frozen head shape")
    y=np.empty((len(x),)+w.shape[1:],'f4')
    a=np.zeros((TILE,x.shape[1]),'f4')
    for lo in range(0,len(x),TILE):
        n=min(TILE,len(x)-lo)
        a[:n]=x[lo:lo+n]
        a[n:]=0
        y[lo:lo+n]=(a@w)[:n]
    STATS['matrix_rows']+=len(x)
    return y

def rewrite(fn,replace):
    """Use source formula verbatim, changing only matrix multiplication ABI."""
    n=ast.parse(textwrap.dedent(inspect.getsource(fn))).body[0]
    class Change(ast.NodeTransformer):
        count=0
        def visit_BinOp(self,node):
            self.generic_visit(node)
            if not isinstance(node.op,ast.MatMult):return node
            self.count+=1
            return ast.copy_location(ast.Call(ast.Name('_product',ast.Load()),[node.left,node.right],[]),node)
    change=Change();n=change.visit(n)
    if change.count!=replace:raise RuntimeError((fn.__name__,change.count))
    g=dict(fn.__globals__,_product=matmul)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[n],type_ignores=[])),fn.__code__.co_filename,'exec'),g)
    return g[n.name]

@contextmanager
def scoped(canonical=False):
    from hold_port import A,S
    with LOCK:
        original=(A.design,A.predict,S.predict)
        design=canonical_functions()[0] if canonical else original[0]
        last=None
        def reuse(z,tc,kind):
            nonlocal last
            if last is not None and z is last[0] and tc is last[1] and kind==last[2]:
                STATS['independent_head_design_reused']+=1
                return last[3]
            v=design(z,tc,kind)
            last=(z,tc,kind,v)
            STATS['design_calculated']+=1
            return v
        try:
            A.design=reuse
            if canonical:
                ap,sp=canonical_functions()[1:]
                ap.__globals__['design']=reuse
                A.predict=ap;S.predict=sp
            yield
        finally:
            A.design,A.predict,S.predict=original

_FUNCS=None
def canonical_functions():
    global _FUNCS
    if _FUNCS is None:
        from hold_port import A,S
        _FUNCS=(rewrite(A.design,1),rewrite(A.predict,2),rewrite(S.predict,1))
    return _FUNCS

def install(*,canonical_menu=True,share_live=True):
    # Scope only to independently published virtual research menus. Live
    # authority does not use canonical products or altered thresholds.
    import menu_port
    original=menu_port.cache_hft
    def menus(*a,**kw):
        with scoped(canonical_menu):return original(*a,**kw)
    menu_port.cache_hft=menus
    if share_live:
        from protected_port import FastHoldPort
        prior=FastHoldPort.forecast
        def forecast(self,*a,**kw):
            with scoped(False):return prior(self,*a,**kw)
        FastHoldPort.forecast=forecast

def install_shared_live():
    """Share exact predictions only between the two frozen callback owners.
    Identical tape, prefix, model arrays and event identity are required.
    Separate callbacks, order state, parity checks and decisions are retained.
    Cache expires at the next received quote, never across market times.
    """
    from protected_port import FastHoldPort
    old_init,old_forecast=FastHoldPort.__init__,FastHoldPort.forecast
    registry={}
    def init(self,*a,**kw):
        old_init(self,*a,**kw)
        key=(id(self.q),id(self.prefix),self.m)
        if key not in registry:
            registry[key]={'first':self,'j':-1,'packets':{}}
        group=registry[key];first=group['first']
        for name in ('mod','pm','m9'):
            x,y=getattr(self,name),getattr(first,name)
            if x.keys()!=y.keys() or any(x[k].shape!=y[k].shape or x[k].dtype!=y[k].dtype or x[k].tobytes()!=y[k].tobytes() for k in x):
                raise ValueError('shared frozen HFT model bank mismatch')
        self._frozen_hft_group=group
    def forecast(self,f,s,j,family):
        group=self._frozen_hft_group
        if j!=group['j']:
            group['packets'].clear();group['j']=j
        key=(f,s,j,family)
        if key in group['packets']:
            STATS['paired_live_packets_reused']+=1
            if self.last!=j:self.pre=self.prefix(self.q[:j+1]);self.last=j
            return group['packets'][key]
        v=old_forecast(self,f,s,j,family)
        for x in v.values():
            if isinstance(x,np.ndarray):x.flags.writeable=False
        group['packets'][key]=v;STATS['paired_live_packets_calculated']+=1
        return v
    FastHoldPort.__init__=init
    FastHoldPort.forecast=forecast
