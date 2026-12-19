"""Native frontier transport of original, independent stage owners.
The original callback bodies are compiled without their ctypes trampoline;
the same owner, namespace, error handling, and call order are retained.
"""
import ast
import ctypes as C
import inspect
import os
from pathlib import Path

class Call(C.Structure):
    _fields_=[('i',C.c_int64*9),('inputs',C.c_void_p*5),('outputs',C.c_void_p*3)]

Batch=C.CFUNCTYPE(C.c_int,C.POINTER(Call),C.c_int)
KEEP=[]
PY_COUNTS={19:[0,0],20:[0,0],21:[0,0]}

def original_body(source,name,ns):
    tree=ast.parse(source)
    found=[node for node in ast.walk(tree) if isinstance(node,ast.FunctionDef) and node.name==name]
    if len(found)!=1:raise RuntimeError(('ambiguous original callback',name,len(found)))
    fn=found[0]
    fn.decorator_list=[]
    fn.name='_dependency_original_'+name
    namespace={}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'<original callback body>','exec'),ns,namespace)
    return namespace[fn.name]

def bind(lib,stage,original,fn,array_fn=None):
    abi=lib.hg_dependency_abi;abi.argtypes=[];abi.restype=C.c_int
    assert abi()==C.sizeof(Call)==136
    if array_fn is not None:
        from . import dependency_packet as packet
        assert packet.native.abi()==abi()
        RawBatch=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_int)
        @RawBatch
        def raw_batch(addr,n):
            try:
                if not packet.native.dispatch(stage,addr,n,array_fn):return 0
                PY_COUNTS[stage][0]+=1;PY_COUNTS[stage][1]+=n
                return 1
            except BaseException:
                import traceback
                traceback.print_exc()
                return 0
        f=lib.hg_dependency_bind
        f.argtypes=[C.c_int,C.c_void_p,RawBatch,C.c_int];f.restype=C.c_int
        assert f(stage,C.cast(original,C.c_void_p),raw_batch,int(os.getenv('TL_DEP_VERIFY')=='1'))
        KEEP.append((original,raw_batch,array_fn,lib))
        return
    ni,na={19:(9,2),20:(9,4),21:(6,5)}[stage]
    @Batch
    def batch(ptr,n):
        try:
            for k in range(n):
                row=ptr[k]
                if not fn(*row.i[:ni],*row.inputs[:na],*row.outputs):return 0
            PY_COUNTS[stage][0]+=1;PY_COUNTS[stage][1]+=n
            return 1
        except BaseException:
            import traceback
            traceback.print_exc()
            return 0
    f=lib.hg_dependency_bind
    f.argtypes=[C.c_int,C.c_void_p,Batch,C.c_int];f.restype=C.c_int
    assert f(stage,C.cast(original,C.c_void_p),batch,int(os.getenv('TL_DEP_VERIFY')=='1'))
    KEEP.append((original,batch,fn,lib))

def install(ns,engine):
    # This is the actual runtime globals dictionary: qualified owner patches
    # remain visible to the original callback body (including arr transport).
    source=(Path(ns['W'])/'run_native.py').read_text()
    lib=C.CDLL(str(Path(engine).resolve()))
    native=os.getenv('TL_DEP_NATIVE_PACKET')=='1'
    if native:
        from . import dependency_packet as packet
        packet.prepare(ns)
    if os.getenv("TL_WU45_MATH")=="1":
        from . import wu45_math
        wu45_math.install()
    for stage in (19,21):
        name=f'v{stage}_cb'
        fn=original_body(source,name,ns)
        array_fn=(packet.callback19(ns) if stage==19 else packet.callback21(ns)) if native else None
        bind(lib,stage,ns[name],fn,array_fn)

def r132_class(base):
    class GroupR132(base):
        def __init__(self,lib,h,q,month):
            super().__init__(lib,h,q,month)
            # The mandatory R132 recipient is the actual V20 owner; do not
            # accidentally substitute the unused early OriginalV20 instance.
            ns=dict(vars(inspect.getmodule(base)),self=self)
            body=original_body(Path(inspect.getfile(base)).read_text(),'cb',ns)
            array_fn=None
            if os.getenv('TL_DEP_NATIVE_PACKET')=='1':
                from . import dependency_packet as packet
                packet.pin(inspect.getfile(base))
                array_fn=packet.callback20(self)
            bind(lib,20,self.callback,body,array_fn)
    return GroupR132

def receipt(engine):
    lib=C.CDLL(str(Path(engine).resolve()))
    f=lib.hg_dependency_stats;f.argtypes=[C.POINTER(C.c_uint64),C.c_int];f.restype=C.c_int
    a=(C.c_uint64*15)();assert f(a,15)
    result={}
    for stage in (19,20,21):
        k=(stage-19)*5
        d=dict(zip(('packets','rows','crossings_avoided','geometry_reused','geometry_verified'),a[k:k+5]))
        assert [d['packets'],d['rows']]==PY_COUNTS[stage] and d['rows']>0,(stage,d,PY_COUNTS)
        if os.getenv('TL_DEP_VERIFY')=='1':assert d['geometry_reused']==d['geometry_verified'],(stage,d)
        result[str(stage)]=d
    return result
