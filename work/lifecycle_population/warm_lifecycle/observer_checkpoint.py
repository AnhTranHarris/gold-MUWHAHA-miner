"""WU33 exact causal observer checkpoint alongside WU32 scanner owners."""
import os,hashlib
from .scanner_checkpoint import ScannerCheckpoint
from . import observer_context as obs
from run_control import atomic_json
class ObserverCheckpoint(ScannerCheckpoint):
    def __init__(self,*args):
        super().__init__(*args);self.observer_results=[]
    def after_block(self,lib,h,end,received,ns,corrective,protector,hold,correct,menus,pipeline,streaming):
        o=obs.OWNER;o.ctx.advance(end-1)
        super().after_block(lib,h,end,received,ns,corrective,protector,hold,correct,menus,pipeline,streaming)
        if end not in self.at:return
        before=self.boundary.read(lib,h,end);c=o.ctx;data=c.state();p=self.out/f'wu33_observer_{end}.bin';tmp=p.with_suffix('.tmp')
        with tmp.open('wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,p);raw=p.read_bytes()
        for bad in (raw[:-1],raw+b'\0',b'X'+raw[1:]):
            try:obs.Context.restore(bad,c.source,c.offset)
            except ValueError:pass
            else:raise RuntimeError('malformed observer state accepted')
        fresh=obs.Context.restore(raw,c.source,c.offset,c.audit)
        if fresh.state()!=data:raise RuntimeError('observer canonical mismatch')
        fresh.count=c.count;fresh.peak=c.peak;fresh.max_span=c.max_span;o.ctx=fresh
        o.audit.flush();os.fsync(o.audit.fileno());o.witness_file.flush();os.fsync(o.witness_file.fileno())
        if self.boundary.read(lib,h,end)!=before:raise RuntimeError('observer boundary changed')
        r=dict(frontier=end,scope_sha256=self.scope,bytes=len(data),sha256=hashlib.sha256(raw).hexdigest(),base=fresh.base,next=fresh.next,retained_quotes=len(fresh.q),active_fill_contexts=len(fresh.active),
               audit_rows=fresh.count,witness_rows=o.witness_count,quote_advances=0,exact=True)
        self.observer_results.append(r);atomic_json(self.out/'observer_recovery_receipt.json',self.observer_results)
        print('WU33 SHARED OBSERVER REHYDRATED',r,flush=True)
    def receipt(self):
        if len(self.observer_results)!=len(self.at):raise RuntimeError('missing observer checkpoint')
        return dict(super().receipt(),shared_observers=self.observer_results)
