"""Experiment: immutable native packet reuse, no adaptive callback memoization."""
from pathlib import Path
import ctypes as C, hashlib, os, inspect
from collections import Counter, OrderedDict
import numpy as np
D=Path(__file__).resolve().parent;lib=C.CDLL(str(D/'graph.so'));P=C.c_void_p;I=C.c_int
lib.tl_bind.argtypes=[I,P,I];lib.tl_bind.restype=I
lib.tl_stats.argtypes=[I,P];lib.tl_stats.restype=I
lib.tl_statefeat.argtypes=[P,P,I,P];lib.tl_statefeat.restype=I
NAMES=('r5a','r5b','r5cde','v4','tr','v6','v7','v8','v9','ev','v12','v13','v14','v15','v16','v17')
KEEP=[];STATS=Counter();PARITY=os.getenv('TL_SPEED12_GRAPH_PARITY')=='1'
def pin(path,digest):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest:raise RuntimeError('Unqualified source: '+str(path))
def statefeat_wrapper(old):
    def exact(B,st):
        if not isinstance(B,np.ndarray) or B.ndim!=2 or B.shape[1]!=239 or B.dtype!=np.float32 or not B.flags.c_contiguous or not len(B):return old(B,st)
        s=np.asarray(st)
        if s.dtype.kind not in 'iu' or np.any(s<0) or np.any(s>6) or s.ndim>1:return old(B,st)
        if s.ndim==1 and len(s) not in (1,len(B)):return old(B,st)
        s=np.ascontiguousarray(np.broadcast_to(s,(len(B),)),dtype='i4')
        out=np.empty((len(B),318),'f4')
        if lib.tl_statefeat(B.ctypes.data,s.ctypes.data,len(B),out.ctypes.data)!=1:raise RuntimeError('statefeat ABI')
        if PARITY:
            ref=old(B,st)
            if ref.tobytes()!=out.tobytes():raise RuntimeError('statefeat byte mismatch')
            STATS['statefeat_checked']+=1
        STATS['statefeat_calls']+=1;STATS['statefeat_rows']+=len(B)
        return out
    return exact
def install(ns):
    if KEEP:raise RuntimeError('Already bound')
    root=Path(ns['__file__']).parent if '__file__' in ns else D.parent.parent/'runtime'/'triple_ledger_cumulative'
    pin(root/'run_native.py','a5bc491f983bd6a460ee4158e6f5ac9898f45610f4fdb8482e787e7d9008b836')
    pin(root/'original_v16/research.py','e0d4097d99a3c9c0714b173a531d92c958489e90316ae3ea54ea8735e004d52a')
    pin(root/'r99_book_connection.py','ad60aa1fb71a26af85de3f280b53c778d8e5b8b6f5bb6a3ad0784be448c50630')
    pin(root/'v16_source.py','8c12240b41fa6f16914bf944b0a29a7221b8d108b7ec08b02238d979c55bad14')
    for i,name in enumerate(NAMES):
        if i>8 and os.getenv('TL_SPEED12_ALL_PACKETS')!='1':continue
        key=name+'_cb'
        old=ns[key]
        if lib.tl_bind(i,C.cast(old,P),int(PARITY))!=1:raise RuntimeError('Bind '+key)
        native=type(old)(C.cast(getattr(lib,'tl_'+name),P).value)
        KEEP.extend((old,native));ns[key]=native
    from r99_book_connection import SourceMath
    init=SourceMath.__init__
    def new_init(self,*args,**kw):
        init(self,*args,**kw)
        f=statefeat_wrapper(self.r['statefeat']);self.r['statefeat']=f;self.p['statefeat']=f
    SourceMath.__init__=new_init
    v=ns['v16']
    if 'statefeat' in v.r:v.r['statefeat']=statefeat_wrapper(v.r['statefeat'])
    from side_geometry import install as geometry_install
    geometry_install(ns,root,PARITY,STATS)
    # V5 raw is intentionally *not* cached as part of this experiment:
    # its received authority and local-prefix update always execute as before.
def stats():
    results={}
    for i,n in enumerate(NAMES):
        v=(C.c_uint64*6)()
        if lib.tl_stats(i,C.cast(v,P))!=1:raise RuntimeError('Stats ABI')
        results[n]=dict(zip(('calls','hits','misses','checked','mismatch','bytes_reused'),v))
    return {'packets':results,'state_pack':dict(STATS)}
