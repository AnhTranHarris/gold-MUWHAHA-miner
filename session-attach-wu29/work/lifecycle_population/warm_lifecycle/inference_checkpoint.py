"""WU29 extends, rather than substitutes for, WU27 and WU28 recovery."""
import ctypes as C
import hashlib,json,os,time
from pathlib import Path
from .lifecycle_checkpoint import LifecycleCheckpoint
from .component_checkpoint import load,MAX_BYTES
from .recovery_boundary import digest,BoundaryCapture
from . import python_inference_state as py
from run_control import atomic_json
NAMES=('frontier','native_rows','bytes','aovl_frontier','frames','probes','events',*[f'v{i}_pending' for i in range(12,22)],'v19_wait','v20_processed','v21_processed')
def bindings(lib):
    exp=lib.hg_wu29_inference_export;exp.argtypes=[C.c_void_p,C.c_void_p,C.c_uint64,C.c_void_p];exp.restype=C.c_int64
    verify=lib.hg_wu29_inference_verify;verify.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64,C.c_void_p];verify.restype=C.c_int
    restore=lib.hg_wu29_inference_restore;restore.argtypes=[C.c_void_p,C.c_void_p,C.c_uint64];restore.restype=C.c_int
    return exp,verify,restore
def capture(exp,h):
    out=(C.c_int64*len(NAMES))();n=exp(h,None,0,out)
    if not 0<n<=MAX_BYTES:raise RuntimeError(f'AOVL export size failed {n}')
    b=C.create_string_buffer(n)
    if exp(h,b,n,out)!=n:raise RuntimeError('AOVL export failed')
    return b.raw,dict(zip(NAMES,out))
def persist(p,data,scope,stats):
    tmp=p.with_suffix('.tmp')
    with tmp.open('wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    os.replace(tmp,p)
    m=dict(version=1,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),scope_sha256=scope,stats=stats,whole_runtime_restore=False,broker_authority=False)
    atomic_json(p.with_suffix('.json'),m)
    return m
def verify_file(lib,path,scope=None):
    data,m=load(path,scope);_,verify,_=bindings(lib);b=C.create_string_buffer(data,len(data));out=(C.c_int64*len(NAMES))()
    if not verify(b,len(data),m['stats']['native_rows'],out) or dict(zip(NAMES,out))!=m['stats']:raise RuntimeError('native AOVL wire failed')
    if verify(b,len(data)-1,m['stats']['native_rows'],out):raise RuntimeError('truncated wire accepted')
    return data,m
class InferenceCheckpoint:
    def __init__(self,out,scope,terminal):
        self.base=LifecycleCheckpoint(out,scope,terminal);self.out=Path(out);self.scope=digest(scope);self.boundary=BoundaryCapture(scope)
        self.at=self.base.at;self.results=[];self.prior=None
    def after_block(self,lib,h,end,received):
        self.base.after_block(lib,h,end)
        if end not in self.at:return
        t=time.monotonic();before=self.boundary.read(lib,h,end)
        exp,verify,restore=bindings(lib);wire,stats=capture(exp,h);pwire,pstats=py.capture(received,end)
        if stats['frontier']!=end or pstats['frontier']!=end:raise RuntimeError('incorrect frontier')
        p=self.out/f'wu29_aovl_{end}.bin';p2=self.out/f'wu29_python_{end}.bin'
        m=persist(p,wire,self.scope,stats);m2=persist(p2,pwire,self.scope,pstats)
        saved,_=verify_file(lib,p,self.scope);psaved,_=load(p2,self.scope);py.unpack(psaved)
        b=C.create_string_buffer(saved,len(saved))
        if restore(h,b,len(saved)-1):raise RuntimeError('accepted truncated native state')
        if self.prior:
            old,oldpy=self.prior
            if restore(h,old,len(old.raw)):raise RuntimeError('accepted old frontier')
            try:py.replace(received,end,oldpy)
            except ValueError:pass
            else:raise RuntimeError('accepted old Python frontier')
        if capture(exp,h)!=(wire,stats) or py.capture(received,end)!=(pwire,pstats):raise RuntimeError('rejection changed state')
        if not restore(h,b,len(saved)):raise RuntimeError('AOVL restore not accepted')
        py.replace(received,end,psaved)
        if capture(exp,h)!=(wire,stats) or py.capture(received,end)!=(pwire,pstats) or self.boundary.read(lib,h,end)!=before:raise RuntimeError('restored state differs')
        self.results.append(dict(native=m,python=m2,exact=True,stale_rejected=self.prior is not None,elapsed_s=time.monotonic()-t,quote_advances=0))
        self.prior=(b,psaved);atomic_json(self.out/'inference_recovery_receipt.json',self.results)
        print('WU29 INFERENCE REHYDRATED',json.dumps(self.results[-1]),flush=True)
    def receipt(self):
        if len(self.results)!=len(self.at):raise RuntimeError('inference recovery missed committed frontier')
        return dict(self.base.receipt(),inference=self.results)
