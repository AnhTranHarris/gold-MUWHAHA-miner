"""WU28 active downstream recovery, with WU27 entry recovery unchanged."""
import ctypes as C
import hashlib,json,os,time
from pathlib import Path
from .component_checkpoint import ComponentCheckpoint as EntryCheckpoint,load,MAX_BYTES
from .recovery_boundary import digest,BoundaryCapture
from run_control import atomic_json

NAMES=('frontier','native_rows','open_id','open_fill','hold_actual','hold_correct','hold_pending_actual','hold_pending_correct','trail_actual','trail_correct','trail_regret','trail_pending','trail_observed','trail_incoming','exit_shadows','cliff_shadows','protection_shadows','exit_records','cliff_records','protection_records','account_attempts','bytes','trail_ingested','trail_published')
def bindings(lib):
    exp=lib.hg_wu28_lifecycle_export;exp.argtypes=[C.c_void_p,C.c_void_p,C.c_uint64,C.c_void_p];exp.restype=C.c_int64
    verify=lib.hg_wu28_lifecycle_verify;verify.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64,C.c_void_p];verify.restype=C.c_int
    restore=lib.hg_wu28_lifecycle_restore;restore.argtypes=[C.c_void_p,C.c_void_p,C.c_uint64];restore.restype=C.c_int
    return exp,verify,restore
def capture(exp,h):
    a=(C.c_int64*len(NAMES))()
    n=exp(h,None,0,a)
    if not 0<n<=MAX_BYTES:raise RuntimeError(f'lifecycle state sizing failed: {n}')
    b=C.create_string_buffer(n)
    if exp(h,b,n,a)!=n:raise RuntimeError('lifecycle state export failed')
    return b.raw,dict(zip(NAMES,a))
def verify_file(lib,path,scope=None):
    data,m=load(path,scope);_,verify,_=bindings(lib)
    b=C.create_string_buffer(data,len(data));a=(C.c_int64*len(NAMES))()
    if not verify(b,len(data),m['stats']['native_rows'],a) or dict(zip(NAMES,a))!=m['stats']:raise RuntimeError('lifecycle wire mismatch')
    if verify(b,len(data)-1,m['stats']['native_rows'],a):raise RuntimeError('truncated lifecycle wire accepted')
    return data,m
class LifecycleCheckpoint:
    def __init__(self,out,scope,terminal):
        self.base=EntryCheckpoint(out,scope,terminal);self.out=Path(out);self.scope=digest(scope);self.terminal=terminal
        self.at=sorted(set(map(int,os.environ['TL_LIFECYCLE_AT'].split(','))))
        if not self.at or not all(0<x<terminal for x in self.at):raise ValueError('invalid lifecycle targets')
        self.boundary=BoundaryCapture(scope);self.results=[];self.prior=None
    def after_block(self,lib,h,end):
        self.base.after_block(lib,h,end)
        if len(self.results)>=len(self.at):return
        target=self.at[len(self.results)]
        if end<target:return
        if end!=target:raise RuntimeError('lifecycle target is not a natural frontier')
        start=time.monotonic();before=self.boundary.read(lib,h,end)
        if before['meta']['open_count']!=1:raise RuntimeError('expected open position at lifecycle test boundary')
        exp,verify,restore=bindings(lib);data,stats=capture(exp,h)
        if stats['frontier']!=end or stats['open_id']<0:raise RuntimeError('invalid lifecycle frontier')
        path=self.out/f'wu28_lifecycle_{end}.bin';tmp=path.with_suffix('.tmp')
        with tmp.open('wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
        m=dict(version=1,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),scope_sha256=self.scope,stats=stats,boundary_sha256=before['sha256'],whole_runtime_restore=False,broker_authority=False)
        atomic_json(path.with_suffix('.json'),m)
        saved,_=verify_file(lib,path,self.scope);b=C.create_string_buffer(saved,len(saved))
        if restore(h,b,len(saved)-1):raise RuntimeError('truncated lifecycle state accepted')
        if self.prior is not None:
            if restore(h,self.prior,len(self.prior.raw)):raise RuntimeError('prior-frontier state accepted')
        if capture(exp,h)!=(data,stats) or self.boundary.read(lib,h,end)!=before:raise RuntimeError('failed restore changed state')
        if not restore(h,b,len(saved)):raise RuntimeError('lifecycle restore rejected')
        if capture(exp,h)!=(data,stats) or self.boundary.read(lib,h,end)!=before:raise RuntimeError('rehydrated lifecycle state differs')
        self.results.append(dict(m,restored_from_disk=True,canonical_bytes_exact=True,native_boundary_exact=True,truncation_rejected=True,stale_frontier_rejected=self.prior is not None,quote_advances_during_restore=0,elapsed_s=time.monotonic()-start))
        self.prior=b
        atomic_json(self.out/'lifecycle_recovery_receipt.json',self.results)
        print('WU28 LIFECYCLE REHYDRATED',json.dumps(self.results[-1]),flush=True)
    def receipt(self):
        if len(self.results)!=len(self.at):raise RuntimeError('not all lifecycle frontiers reached')
        return dict(self.base.receipt(),lifecycle=self.results)
