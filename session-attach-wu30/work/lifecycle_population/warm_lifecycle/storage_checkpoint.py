"""Independently reconstruct full owner storage, retaining existing recovery layers."""
import ctypes as C
import gzip,hashlib,json,os,time
from pathlib import Path
from .inference_checkpoint import InferenceCheckpoint
from .recovery_boundary import digest,BoundaryCapture
from . import python_owner_checkpoint as owners
from run_control import atomic_json
NAMES=('frontier','native_rows','uncompressed_bytes','frames','probes','events','v11_quotes_bound','v8_committed','v6_committed','v7_committed')
def bind(lib):
    exp=lib.hg_wu30_storage_export;exp.argtypes=[C.c_void_p,C.c_char_p,C.c_void_p];exp.restype=C.c_int
    ver=lib.hg_wu30_storage_verify;ver.argtypes=[C.c_char_p,C.c_char_p,C.c_uint64,C.c_uint64,C.c_void_p];ver.restype=C.c_int
    res=lib.hg_wu30_storage_restore;res.argtypes=[C.c_void_p,C.c_char_p];res.restype=C.c_int
    return exp,ver,res
def sha(p,gz=False):
    with (gzip.open if gz else open)(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def publish(tmp,p,scope,stats):
    with tmp.open('rb') as f:os.fsync(f.fileno())
    os.replace(tmp,p)
    m=dict(version=1,scope_sha256=scope,stats=stats,bytes=p.stat().st_size,sha256=sha(p),canonical_sha256=sha(p,True),raw_quote_tape_included=False,whole_runtime_restore=False)
    atomic_json(p.with_suffix('.json'),m);return m
def export(exp,h,p):
    out=(C.c_int64*len(NAMES))()
    if not exp(h,os.fsencode(p),out):raise RuntimeError('native storage export failed')
    return dict(zip(NAMES,out))
def verify_file(lib,p,scope=None):
    p=Path(p);m=json.loads(p.with_suffix('.json').read_text());s=m['stats']
    if (scope is not None and m['scope_sha256']!=scope) or p.stat().st_size!=m['bytes'] or sha(p)!=m['sha256']:raise ValueError('native storage integrity')
    _,ver,_=bind(lib);copy=p.with_suffix('.verify.tmp');out=(C.c_int64*len(NAMES))()
    try:
        if not ver(os.fsencode(p),os.fsencode(copy),s['native_rows'],s['frontier'],out) or dict(zip(NAMES,out))!=s or sha(copy,True)!=m['canonical_sha256']:raise RuntimeError('independent native storage reconstruction mismatch')
    finally:copy.unlink(missing_ok=True)
    return m
class StorageCheckpoint:
    def __init__(self,out,scope,terminal):
        self.base=InferenceCheckpoint(out,scope,terminal);self.at=self.base.at;self.out=Path(out);self.scope=digest(scope);self.boundary=BoundaryCapture(scope);self.results=[];self.prior=None
    def after_block(self,lib,h,end,received,ns):
        self.base.after_block(lib,h,end,received)
        if end not in self.at:return
        t=time.monotonic();before=self.boundary.read(lib,h,end);exp,ver,res=bind(lib)
        p=self.out/f'wu30_aovl_storage_{end}.gz';q=self.out/f'wu30_python_owners_{end}.gz';tmp=p.with_suffix('.tmp');tmq=q.with_suffix('.tmp')
        s=export(exp,h,tmp)
        if s['frontier']!=end:raise RuntimeError('native storage frontier')
        m=publish(tmp,p,self.scope,s);s2=owners.save(tmq,ns,end);m2=publish(tmq,q,self.scope,s2)
        verify_file(lib,p,self.scope)
        if self.prior:
            old,oldq=self.prior
            if res(h,os.fsencode(old)):raise RuntimeError('accepted stale storage')
            try:owners.load(oldq,end,None)
            except ValueError:pass
            else:raise RuntimeError('accepted stale Python owner')
        with p.open('rb') as f:tmp.write_bytes(f.read(64))
        if ver(os.fsencode(tmp),os.fsencode(tmq),s['native_rows'],end,None) or res(h,os.fsencode(tmp)):raise RuntimeError('accepted truncated native storage')
        tmp.unlink(missing_ok=True);tmq.unlink(missing_ok=True)
        if not res(h,os.fsencode(p)):raise RuntimeError('native storage restoration refused')
        if sha(q)!=m2['sha256']:raise RuntimeError('owner integrity')
        handles=owners.load(q,end,ns)
        if export(exp,h,tmp)!=s or sha(tmp,True)!=m['canonical_sha256'] or owners.save(tmq,ns,end)!=s2 or sha(tmq,True)!=m2['canonical_sha256'] or self.boundary.read(lib,h,end)!=before:raise RuntimeError('owner state after replacement differs')
        tmp.unlink();tmq.unlink()
        self.results.append(dict(native=m,python=m2,native_handles_rebuilt=handles,quote_advances=0,exact=True,stale_rejected=self.prior is not None,truncated_rejected=True,elapsed_s=time.monotonic()-t))
        self.prior=(p,q);atomic_json(self.out/'storage_recovery_receipt.json',self.results)
        print('WU30 STORAGE REHYDRATED',json.dumps(self.results[-1]),flush=True)
    def receipt(self):
        if len(self.results)!=len(self.at):raise RuntimeError('storage missed committed frontier')
        return dict(self.base.receipt(),storage=self.results)
