"""Resident group of pinned frozen LightGBM heads. Calls the same official
single-row FastConfig prediction API in original head order; no tree rewrite.
Only installed on identified immutable inherited inference call sites."""
import ctypes as C, hashlib, inspect, os, textwrap, types
from pathlib import Path
from collections import Counter, OrderedDict
import numpy as np
from lightgbm.basic import _LIB, _safe_call
import lightgbm as lgb
P=C.c_void_p; I=C.c_int
D=Path(__file__).resolve().parent; W=D.parent.parent/'runtime/triple_ledger_cumulative'
lib=C.CDLL(str(D/'group.so'))
group=lib.tl_group;group.argtypes=[P,P,I,P,P];group.restype=I
init=_LIB.LGBM_BoosterPredictForMatSingleRowFastInit
init.argtypes=[P,I,I,I,I,I,C.c_char_p,C.POINTER(P)];init.restype=I
run=_LIB.LGBM_BoosterPredictForMatSingleRowFast
free=_LIB.LGBM_FastConfigFree;free.argtypes=[P];free.restype=I
fn=C.cast(run,P)
STATS=Counter()
PARITY=os.getenv('TL_SPEED11_GROUP_PARITY')=='1'
PINS={'run_native.py':'a5bc491f983bd6a460ee4158e6f5ac9898f45610f4fdb8482e787e7d9008b836',
      'v5_source.py':'e2c86d5d993e5c99ff83a4463dfb06416acd3e97f7d7de7042e71e8a694fd4ca',
      'v7_source.py':'d4d4f5df7f4de9ace6913757be5612a4fed70413dd220a61c331d92edb35c5d8'}
def pin(name):
    if hashlib.sha256((W/name).read_bytes()).hexdigest()!=PINS[name]:raise RuntimeError('Unqualified group source '+name)
class Configs:
    def __init__(self,models,x):
        self.models=tuple(models);self.ptr=(P*len(models))()
        try:
            for j,m in enumerate(models):
                p=P()
                _safe_call(init(m._handle,0,0,m.best_iteration,0 if x.dtype==np.float32 else 1,x.shape[1],b'num_threads=1',C.byref(p)))
                self.ptr[j]=p.value
        except BaseException:
            self.close();raise
    def close(self):
        for j,p in enumerate(self.ptr):
            if p:free(p);self.ptr[j]=None
    def __del__(self):self.close()
class Group:
    def __init__(self,models,name):
        self.models=tuple(models);self.name=name;self.cache={};self.memo=OrderedDict()
        self.valid=bool(self.models) and all(type(m) is lgb.Booster and m.num_model_per_iteration()==1 for m in models)
        self.nf=self.models[0].num_feature() if self.valid else -1
        self.valid=self.valid and all(m.num_feature()==self.nf for m in models)
        # Owner-held immutable frozen heads. An unexpected handle/iteration
        # revision does not reuse the prior native FastConfig.
        self.identity=tuple((m._handle.value,m.best_iteration) for m in models) if self.valid else ()
    def original(self,x):return np.column_stack([m.predict(x,num_threads=1) for m in self.models])
    def __call__(self,x):
        if self.valid and self.identity!=tuple((m._handle.value,m.best_iteration) for m in self.models):
            self.cache.clear();self.memo.clear();self.valid=False
        if not self.valid or type(x) is not np.ndarray or x.shape!=(1,self.nf) or x.dtype not in (np.dtype('f4'),np.dtype('f8')) or not x.flags.c_contiguous:
            STATS[self.name+'_fallback']+=1;return self.original(x)
        key=x.dtype.str; witness=(key,x.tobytes())
        if witness in self.memo:
            out=self.memo[witness].copy();self.memo.move_to_end(witness)
            STATS[self.name+'_reuse']+=1
        else:
            if key not in self.cache:self.cache[key]=Configs(self.models,x)
            out=np.empty((1,len(self.models)),'f8')
            if not group(fn,self.cache[key].ptr,len(self.models),x.ctypes.data,out.ctypes.data):raise RuntimeError('Native LightGBM group failure '+self.name)
            self.memo[witness]=out.copy()
            if len(self.memo)>128:self.memo.popitem(last=False)
            STATS[self.name+'_native_dispatch']+=1
        if PARITY:
            ref=self.original(x)
            if out.tobytes()!=ref.tobytes():raise AssertionError('Native group parity '+self.name)
            STATS[self.name+'_parity']+=1;STATS['head_parity']+=len(self.models)
        STATS[self.name]+=1;STATS['heads']+=len(self.models)
        return out
def install_infer(ns):
    pin('run_native.py')
    # Keep original reductions, output shape and float32 rounding.
    for name,bank,w in [('infer','models','weight'),('infer2','r2models','r2weight'),('infer3','r3models','r3weight')]:
        old=ns[name];g=old.__globals__;models=[m for row in g[bank] for m in row]
        resident=Group(models,name)
        def fast(x,old=old,name=name,resident=resident,weight=g[w]):
            if len(x)!=1:return old(x)
            pred=resident(x[:,:228] if name=='infer3' else x).astype('f4').reshape(-1,2,2)
            score=pred.max(axis=2)+weight*x[:,232:234] if name=='infer3' else pred[:,:,1]+weight*pred[:,:,0]
            out=np.column_stack((pred.reshape(-1,4),score)).astype('f4')
            if PARITY:
                ref=old(x)
                if out.tobytes()!=ref.tobytes():raise AssertionError('Full packet '+name)
                STATS[name+'_packet']+=1
            return out
        g[name]=fast;ns[name]=fast
def compile_method(cls,name,replacements,scope):
    original=getattr(cls,name);s=textwrap.dedent(inspect.getsource(original))
    for a,b in replacements:
        if s.count(a)!=1:raise RuntimeError('Nonunique original group hook '+a)
        s=s.replace(a,b,1)
    env=dict(original.__globals__,**scope);exec(compile(s,'<speed11 frozen group '+cls.__name__+'>','exec'),env);return original,env[name]
def install(ns):
    install_infer(ns)
    for name in ('v5_source.py','v7_source.py'):pin(name)
    from v5_source import OriginalV5
    from v7_source import OriginalV7
    # Hold immutable groups on exactly the live owner, not a substitute model.
    mark="np.column_stack([self.models[k].booster_.predict(X,num_threads=1) for k in self.modelnames])"
    original,fast=compile_method(OriginalV5,'raw',[(mark,'tl_predict(self,X)')],{'tl_predict':lambda s,x:s._speed11_group(x)})
    def v5wrap(s,*a,**k):
        if not hasattr(s,'_speed11_group'):s._speed11_group=Group([s.models[k].booster_ for k in s.modelnames],'v5')
        out=fast(s,*a,**k)
        if PARITY:
            ref=original(s,*a,**k)
            if any(x.tobytes()!=y.tobytes() for x,y in zip(out,ref)):raise AssertionError('V5 full packet')
            STATS['v5_packet']+=1
        return out
    OriginalV5.raw=v5wrap
    old7,fast7=compile_method(OriginalV7,'calculate',[
      ("np.column_stack([m.booster_.predict(x[ix],num_threads=1) for m in self.h[f'tree{k}']])","tl_predict(self,'narrow',k,x[ix])"),
      ("np.column_stack([m.booster_.predict(x[ix],num_threads=1) for m in b['mods'][k]])","tl_predict(self,'broad',k,x[ix])")],
      {'tl_predict':lambda s,tag,k,x:s._speed11_groups[tag,k](x)})
    def v7wrap(s,*a,**k):
        if not hasattr(s,'_speed11_groups'):
            s._speed11_groups={(tag,i):Group([m.booster_ for m in (s.h[f'tree{i}'] if tag=='narrow' else s.b['mods'][i])],f'v7_{tag}_{i}') for tag in ('narrow','broad') for i in (0,1)}
        out=fast7(s,*a,**k)
        if PARITY:
            ref=old7(s,*a,**k)
            if out.tobytes()!=ref.tobytes():raise AssertionError('V7 full packet')
            STATS['v7_packet']+=1
        return out
    OriginalV7.calculate=v7wrap
    return STATS
