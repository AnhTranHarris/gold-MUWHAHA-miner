"""WU31: live paired downstream recovery at causal checkpoints.
No policy modifications; exact restored component state is required.
"""
import ctypes as C,hashlib,os,json,time
from pathlib import Path
from .storage_checkpoint import StorageCheckpoint,sha,publish
from . import component_checkpoint as entry,lifecycle_checkpoint as life,downstream_owner_checkpoint as owner
from .recovery_boundary import BoundaryCapture,digest
from run_control import atomic_json

def target_blocks():
    return sorted(set(map(int,os.environ['TL_DOWNSTREAM_AT'].split(','))))
def native_cut(lib,h,end,scope,boundary,out,tag):
    before=boundary.read(lib,h,end);results={}
    for name,module,export in [('position',entry,entry.export),('lifecycle',life,life.capture)]:
        exp,verify,res=module.bindings(lib);data,st=export(exp,h)
        if st['frontier']!=end:raise ValueError('native paired frontier')
        p=out/f'wu31_{tag}_{name}_{end}.bin';tmp=p.with_suffix('.tmp')
        with tmp.open('wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
        m=dict(version=1,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),scope_sha256=scope,stats=st,whole_runtime_restore=False)
        atomic_json(p.with_suffix('.json'),m)
        data,_=entry.load(p,scope);b=C.create_string_buffer(data,len(data));a=(C.c_int64*len(module.NAMES))()
        if not verify(b,len(data),st['native_rows'],a) or dict(zip(module.NAMES,a))!=st:raise RuntimeError('paired native decode')
        if res(h,b,len(data)-1) or boundary.read(lib,h,end)!=before:raise RuntimeError('paired corrupt state accepted')
        if not res(h,b,len(data)) or export(exp,h)!=(data,st) or boundary.read(lib,h,end)!=before:raise RuntimeError('paired native replacement differs')
        results[name]=m
    return dict(boundary=before,states=results)
class DownstreamCheckpoint:
    def __init__(self,out,scope,terminal):
        self.base=None if os.getenv('TL_WU31_RETEST_PARENT')=='0' else StorageCheckpoint(out,scope,terminal);self.out=Path(out);self.scope=digest(scope);self.boundary=BoundaryCapture(scope);self.at=target_blocks();self.results=[]
        if not self.at or not all(0<x<terminal for x in self.at):raise ValueError('invalid downstream target')
    def after_block(self,lib,h,end,received,ns,corrective,protector,hold,correct,menus,pipeline,streaming):
        if self.base is not None:self.base.after_block(lib,h,end,received,ns)
        if end not in self.at:return
        t=time.monotonic()
        actual=native_cut(lib,h,end,self.scope,self.boundary,self.out,'actual')
        other=native_cut(lib,corrective,end,self.scope,self.boundary,self.out,'corrective')
        args=(protector,hold,correct,menus,pipeline,streaming)
        p=self.out/f'wu31_downstream_{end}.gz';tmp=p.with_suffix('.tmp')
        counts=owner.save(tmp,end,*args);m=publish(tmp,p,self.scope,counts)
        if sha(p)!=m['sha256']:raise RuntimeError('downstream digest mismatch')
        if self.results:
            old=self.out/f"wu31_downstream_{self.results[-1]['frontier']}.gz"
            try:owner.load(old,end)
            except ValueError:pass
            else:raise RuntimeError('accepted stale downstream')
        with p.open('rb') as f:tmp.write_bytes(f.read(64))
        try:owner.load(tmp,end)
        except (EOFError,ValueError):pass
        else:raise RuntimeError('accepted truncated downstream')
        tmp.unlink()
        n=owner.restore(p,end,*args)
        if owner.save(tmp,end,*args)!=counts or sha(tmp,True)!=m['canonical_sha256']:raise RuntimeError('downstream canonical replacement differs')
        tmp.unlink()
        j=owner.journal_restore(self.out/f'wu31_hold_journal_{end}.sqlite',pipeline)
        if self.boundary.read(lib,h,end)!=actual['boundary'] or self.boundary.read(lib,corrective,end)!=other['boundary']:raise RuntimeError('paired boundary changed')
        r=dict(frontier=end,actual=actual,corrective=other,python=m,owners_reconstructed=n,hold_journal=j,quote_advances=0,exact=True,elapsed_s=time.monotonic()-t)
        self.results.append(r);atomic_json(self.out/'downstream_recovery_receipt.json',self.results)
        print('WU31 DOWNSTREAM REHYDRATED',json.dumps(r),flush=True)
    def receipt(self):
        if len(self.results)!=len(self.at):raise RuntimeError('missed downstream recovery frontier')
        return dict(self.base.receipt() if self.base is not None else {'parent_checkpoint_retest':False},downstream=self.results)
