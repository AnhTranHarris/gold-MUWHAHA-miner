"""Opt-in exact V5 prefix reuse. No fitted model, label, source expression,
book, lookback or authority is removed. One instance per native V5 owner."""
import ast, os, ctypes
from pathlib import Path
import numpy as np

def derived(owner):
    # Extract the untouched historical expert and regime assignments.
    src=Path(owner.root)/'research.py'
    node=next(n for n in ast.parse(src.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='score')
    want={'pr','vol','tr','group'}
    selected=[n for n in node.body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in want]
    assert [n.targets[0].id for n in selected]==['pr','vol','tr','group']
    fn=ast.parse('def derive(a):\n z=basis(a)\n return z,pr,group\n').body[0]
    fn.body[1:1]=selected
    scope=dict(owner.score.__globals__)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),str(src),'exec'),scope)
    return scope['derive']

# Native bytewise comparison, without allocating a full NumPy boolean matrix.
try:
    _memcmp=ctypes.CDLL(None).memcmp
    _memcmp.argtypes=(ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t)
    _memcmp.restype=ctypes.c_int
except (AttributeError,OSError):
    _memcmp=None
def same(a,b):
    if _memcmp is not None and a.flags.c_contiguous and b.flags.c_contiguous:
        return _memcmp(a.ctypes.data,b.ctypes.data,a.nbytes)==0
    return np.array_equal(a.view('u8'),b.view('u8'))

class Prefix:
    def __init__(self,owner,tail=False):
        self.owner=owner;self.derive=derived(owner);self.tail=tail
        self.cap=0;self.n=0;self.rebuilds=0;self.new_rows=0
        self.features=owner.score.__globals__['features'];self.fit=owner.au['fit']
        self.names=('Static_fusion','Context_authority')
    def allocate(self,n):
        if n<=self.cap:return
        cap=max(n,256,2*self.cap)
        for name,width,dtype in [('raw',30,'f8'),('pr',19,'f8'),('group',None,'i8'),('f0',19,'f8'),('f1',103,'f8')]:
            if self.tail and name in ('f0','f1'):continue
            out=np.empty((cap,) if width is None else (cap,width),dtype)
            if self.cap:out[:self.n]=getattr(self,name)[:self.n]
            setattr(self,name,out)
        self.cap=cap
    def static(self,raw,a):
        if raw.dtype!=np.float64 or raw.ndim!=2 or raw.shape[1]!=30 or not len(raw):
            raise ValueError('V5 prefix requires original float64 raw rows')
        n=len(raw);c=n-1
        # The last row is a speculative query. Never commit it until the
        # native runtime publishes it in the historical prefix.
        if c<self.n or (self.n and not same(raw[:self.n],self.raw[:self.n])):
            self.n=0;self.rebuilds+=1
        self.allocate(n)
        i=self.n
        aa={k:v[i:n] for k,v in a.items()}
        z,p,g=self.derive(aa)
        self.raw[i:n]=raw[i:n];self.pr[i:n]=p;self.group[i:n]=g
        if not self.tail:
            self.f0[i:n]=self.features(aa,False);self.f1[i:n]=self.features(aa,True)
        self.n=c;self.new_rows+=n-i
        # Full-shape BLAS is the default. The additional tail mode must be
        # qualified on the exact deployment BLAS/compiler/CPU first.
        k=n if not self.tail or n<8 else 4+n%4
        if self.tail:
            ta={key:value[n-k:n] for key,value in a.items()}
            f0=self.features(ta,False);f1=self.features(ta,True)
        else:
            f0=self.f0[:n];f1=self.f1[:n]
        p0=self.fit[self.names[0]].predict_proba(f0)[-1:]
        p1=self.fit[self.names[1]].predict_proba(f1)[-1:]
        return z[-1:],self.pr[:n],self.group[:n],p0[:,1],p1[:,1]

def build(owner,cache):
    # Keep the original online function (already incremental in speed3),
    # put only the final immutable probabilities into the cooperation path.
    src=Path(owner.root)/'research.py'
    node=next(n for n in ast.parse(src.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='score')
    # Take the unchanged prefix/online/cooperation algebra from the source.
    anchor=next(i for i,n in enumerate(node.body) if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Subscript) and isinstance(n.targets[0].slice,ast.Constant) and n.targets[0].slice.value=='Adaptive_authority')
    online=node.body[anchor]
    tail=node.body[anchor+1:]
    start=ast.parse("""def score(a,raw):
 z,pr,group,p0,p1=cache.static(raw,a)
 p=a['ps'][-1:];base=a['base'][-1:];opp=a['opp'][-1:]
 ss={}
 ss['v4']=base
 ss['Sequence_native']=p[:,0];ss['Sequence_ledger']=p[:,1];ss['Sequence_late']=p[:,2]
 ss['Sequence_mix']=.5*p[:,0]+.25*p[:,1]+.25*p[:,2]
 ss['Static_fusion']=p0;ss['Context_authority']=p1
 valid=a['v'][:,1]&(a['t']-a['dt']<=2000);y=a['y'];ex=(y[:,:,1]>0).sum(1)==1
""").body[0]
    start.body.extend([online,*ast.parse("ss['Adaptive_authority']=ss['Adaptive_authority'][-1:];group=group[-1:];pr=pr[-1:]").body,*tail])
    start.body[-1].value.elts.append(ast.Name('z',ast.Load()))
    scope=dict(owner.score.__globals__);scope['cache']=cache
    exec(compile(ast.fix_missing_locations(ast.Module(body=[start],type_ignores=[])),str(src),'exec'),scope)
    return scope['score']

def install(ns):
    owner=ns['v5'];reference=owner.authority_last
    cache=Prefix(owner,tail=os.getenv('TL_V5_TAIL_EXPERIMENT')=='1');score=build(owner,cache)
    def last(X,raw,meta,y,v):
        a=owner.unpack(raw,meta,y,v)
        ss,group,pr,prob,basis=score(a,raw)
        assert tuple(ss)==owner.names and basis.shape==(1,19)
        dirs=np.column_stack([ss[k][0] for k in owner.names]);op=np.column_stack([ss[k][1] for k in owner.names])
        threshold=np.column_stack([ss[k][1]>=t for k in owner.names for t in owner.selection['thresholds'][k].values()])
        out=np.ascontiguousarray(np.column_stack((X,raw[-1:],basis,pr,group,*prob.values(),dirs,op,threshold)),dtype='f8')
        assert out.shape==(1,492) and np.isfinite(out).all()
        if os.getenv('TL_SPEED6_PARITY')=='1':
            np.testing.assert_array_equal(out,reference(X,raw,meta,y,v))
        return out
    owner.authority_last=last
    return cache
