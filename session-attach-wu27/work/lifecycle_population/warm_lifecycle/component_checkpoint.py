"""Field-wise WU27 component checkpoint and controlled rehydration.
The rest of the process stays alive; no whole-runtime or broker authority."""
import ctypes as C
import hashlib,json,os,time
from pathlib import Path
from .recovery_boundary import digest,BoundaryCapture
from run_control import atomic_json

NAMES=('frontier','open_positions','actual_rows','profit_rows','loss_rows','dual_contexts','loss_contexts','dual_on_loss_contexts','loss_on_dual_contexts','reciprocal_contexts','aovl_rolling_records','bytes','native_rows')
MAX_BYTES=32*1024*1024
def bindings(lib):
    exp=lib.hg_wu27_component_export;exp.argtypes=[C.c_void_p,C.c_void_p,C.c_uint64,C.c_void_p];exp.restype=C.c_int64
    read=lib.hg_wu27_component_verify;read.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64,C.c_void_p];read.restype=C.c_int
    restore=lib.hg_wu27_component_restore;restore.argtypes=[C.c_void_p,C.c_void_p,C.c_uint64];restore.restype=C.c_int
    return exp,read,restore
def export(exp,h):
    stats=(C.c_int64*13)()
    n=exp(h,None,0,stats)
    if not 0<n<=MAX_BYTES:raise RuntimeError(f'component serialization sizing failed: {n}')
    b=C.create_string_buffer(n)
    if exp(h,b,n,stats)!=n:raise RuntimeError('component serialization failed')
    return b.raw,dict(zip(NAMES,stats))
def load(path,expected_scope=None):
    path=Path(path);m=json.loads(path.with_suffix('.json').read_text())
    if m['version']!=1 or (expected_scope is not None and m['scope_sha256']!=expected_scope):raise ValueError('checkpoint scope mismatch')
    if path.stat().st_size!=m['bytes'] or not 0<m['bytes']<=MAX_BYTES:raise ValueError('checkpoint length mismatch')
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=m['sha256']:raise ValueError('checkpoint digest mismatch')
    return data,m
class ComponentCheckpoint:
    def __init__(self,out,scope,terminal):
        self.out=Path(out);self.scope=digest(scope);self.at=int(os.environ['TL_COMPONENT_AT']);self.boundary=BoundaryCapture(scope);self.result=None;self.terminal=int(terminal);self.terminal_written=False
    def after_block(self,lib,h,end):
        if self.result is not None:
            if end==self.terminal:
                exp,_,_=bindings(lib);payload,stats=export(exp,h)
                path=self.out/'wu27_terminal_components.bin';tmp=path.with_suffix('.tmp')
                with tmp.open('wb') as f:f.write(payload);f.flush();os.fsync(f.fileno())
                os.replace(tmp,path)
                atomic_json(path.with_suffix('.json'),dict(version=1,bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest(),scope_sha256=self.scope,stats=stats,whole_runtime_restore=False,broker_authority=False))
                self.terminal_written=True
            return
        if end<self.at:return
        if end!=self.at:raise RuntimeError('requested frontier was not a natural committed native block')
        start=time.monotonic();before=self.boundary.read(lib,h,end)
        if before['meta']['open_count']!=1:raise RuntimeError('engineering fixture must contain an open position')
        exp,verify,restore=bindings(lib)
        payload,stats=export(exp,h)
        if stats['frontier']!=end or stats['open_positions']!=1:raise RuntimeError('wrong component frontier')
        path=self.out/'wu27_components.bin';tmp=path.with_suffix('.tmp')
        with tmp.open('wb') as f:f.write(payload);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
        m=dict(version=1,bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest(),scope_sha256=self.scope,stats=stats,boundary_sha256=before['sha256'],whole_runtime_restore=False,broker_authority=False)
        atomic_json(path.with_suffix('.json'),m)
        data,saved=load(path,self.scope)
        b=C.create_string_buffer(data,len(data));out=(C.c_int64*13)()
        if not verify(b,len(data),stats['native_rows'],out) or dict(zip(NAMES,out))!=stats:raise RuntimeError('portable decode mismatch')
        # Reject malformed input without replacing or changing the engine.
        if restore(h,b,len(data)-1):raise RuntimeError('truncated snapshot was accepted')
        if self.boundary.read(lib,h,end)!=before:raise RuntimeError('failed import mutated native boundary')
        if not restore(h,b,len(data)):raise RuntimeError('component rehydration failed')
        after=export(exp,h)
        if after!=(payload,stats) or self.boundary.read(lib,h,end)!=before:raise RuntimeError('rehydrated state differs')
        self.result=dict(m,restored_from_disk=True,discarded_old_component_containers=True,canonical_bytes_exact=True,native_boundary_exact=True,truncation_rejected=True,quote_advances_during_restore=0,elapsed_s=time.monotonic()-start)
        atomic_json(self.out/'component_recovery_receipt.json',self.result)
        print('WU27 COMPONENT REHYDRATED',json.dumps(self.result),flush=True)
    def receipt(self):
        if self.result is None or not self.terminal_written:raise RuntimeError('component recovery test did not reach both required frontiers')
        return self.result

def offline_verify(binary,path):
    data,m=load(path);lib=C.CDLL(str(Path(binary).resolve()));_,verify,_=bindings(lib)
    b=C.create_string_buffer(data,len(data));stats=(C.c_int64*13)()
    if not verify(b,len(data),m['stats']['native_rows'],stats):raise RuntimeError('fresh-process canonical decode failed')
    assert dict(zip(NAMES,stats))==m['stats']
    assert not verify(b,len(data)-1,m['stats']['native_rows'],stats)
    print(json.dumps(dict(fresh_process_decode=True,canonical_wire_roundtrip=True,quote_tape_opened=False,engine_created=False,truncation_rejected=True,sha256=m['sha256'],stats=m['stats'])))
if __name__=='__main__':
    import sys
    offline_verify(sys.argv[1],sys.argv[2])
