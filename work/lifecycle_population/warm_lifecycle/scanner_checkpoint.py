"""WU32 R61 scanner state: exact replacement without replay of the old prefix."""
import ctypes as C
import hashlib
import os
import time
from pathlib import Path
from .downstream_checkpoint import DownstreamCheckpoint
from run_control import atomic_json
W=Path(__file__).resolve().parent
P=C.c_void_p; I=C.c_int; U=C.c_uint64
class ScannerABI:
    def __init__(self,path):
        self.lib=C.CDLL(str(path))
        def bind(name,args,ret):
            f=getattr(self.lib,name);f.argtypes=args;f.restype=ret;return f
        self.make=bind('h06r4t_stream_new',[],P)
        self.free=bind('h06r4t_stream_free',[P],None)
        self.step=bind('h06r4t_stream_step',[P,P,I,P,P,P],I)
        self.suffix=bind('wu32_r61_step_suffix',[P,P,I,I,P,P,P],I)
        self.exp=bind('wu32_r61_export',[P,P,U],C.c_int64)
        self.imp=bind('wu32_r61_import',[P,U],P)
        self.stat=bind('wu32_r61_stats',[P,P],I)
    def state(self,h):
        n=self.exp(h,None,0)
        if not 0<n<=64*1024*1024:raise RuntimeError(('R61 state size',n))
        b=C.create_string_buffer(n)
        if self.exp(h,b,n)!=n:raise RuntimeError('R61 export')
        return b.raw
    def stats(self,h):
        a=(C.c_int64*4)()
        if not self.stat(h,a):raise RuntimeError('R61 stats')
        return dict(zip(('next','base','retained_quotes','retained_span_ms'),a))
    def restore(self,b):
        return self.imp(C.create_string_buffer(b,len(b)),len(b))
class GridABI(ScannerABI):
    def __init__(self,path):
        self.lib=C.CDLL(str(path))
        def bind(name,args,ret):
            f=getattr(self.lib,name);f.argtypes=args;f.restype=ret;return f
        self.make=bind('make',[P,I],P);self.lib.destroy.argtypes=[P];self.lib.destroy.restype=None;self.free=self.lib.destroy
        self.step=bind('observed_grid',[P,I,C.c_int8,I,P,P,P],I)
        self.suffix=bind('wu32_grid_step_suffix',[P,P,I,I,C.c_int8,I,P,P,P],I)
        self.exp=bind('wu32_grid_export',[P,P,U],C.c_int64)
        self.imp=bind('wu32_grid_import',[P,U],P)
        self.stat=bind('wu32_grid_stats',[P,P],I)
        self.attach=bind('wu32_grid_attach',[P,P,I],I)
    def stats(self,h):
        a=(C.c_int64*4)()
        if not self.stat(h,a):raise RuntimeError('grid stats')
        return dict(zip(('next','base','retained_quotes','retained_bars'),a))
def grid_abi():return GridABI(W/'hazard_grid_state.so')
def abi():return ScannerABI(W/'r61_scanner_state.so')
def setup_scanners():
    from h06r4t_event_connection import __dict__ as module
    a=abi();module.update(S=a.lib,make=a.make,free=a.free,step=a.step)
    if os.getenv('TL_GRID_STATE')=='1':
        import h06r4b_event_connection as hazard
        g=grid_abi();hazard.OBS_GRID=g.lib
class ScannerCheckpoint(DownstreamCheckpoint):
    def __init__(self,*a):
        super().__init__(*a);self.scanner_results=[];self.codec=abi();self.grid=grid_abi() if os.getenv('TL_GRID_STATE')=='1' else None
    def after_block(self,lib,h,end,received,ns,corrective,protector,hold,correct,menus,pipeline,streaming):
        super().after_block(lib,h,end,received,ns,corrective,protector,hold,correct,menus,pipeline,streaming)
        if end not in self.at:return
        t=time.monotonic();a=self.codec;scan=pipeline.t.scan
        before=self.boundary.read(lib,h,end);stats=a.stats(scan.h);data=a.state(scan.h)
        if stats['next']>end:raise RuntimeError('R61 future quote')
        p=self.out/f'wu32_r61_{end}.bin';tmp=p.with_suffix('.tmp')
        with tmp.open('wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
        raw=p.read_bytes();digest=hashlib.sha256(raw).hexdigest()
        for bad in (raw[:-1],raw+b'\0',bytes([raw[0]^1])+raw[1:]):
            x=a.restore(bad)
            if x:a.free(x);raise RuntimeError('malformed R61 accepted')
        new=a.restore(raw)
        if not new:raise RuntimeError('R61 decode')
        if a.state(new)!=data or a.stats(new)!=stats:
            a.free(new);raise RuntimeError('R61 replacement differs')
        old=scan.h;scan.h=new;a.free(old)
        if self.boundary.read(lib,h,end)!=before:raise RuntimeError('R61 changed boundary')
        r=dict(frontier=end,scope_sha256=self.scope,bytes=len(raw),sha256=digest,stats=stats,quote_advances=0,exact=True,elapsed_s=time.monotonic()-t)
        if self.grid is not None:
            g=self.grid;owner=pipeline.b;gs=g.stats(owner.e);data=g.state(owner.e)
            if gs['next']>end:raise RuntimeError('grid future quote')
            p=self.out/f'wu32_grid_{end}.bin';tmp=p.with_suffix('.tmp')
            with tmp.open('wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
            os.replace(tmp,p);raw=p.read_bytes()
            for bad in (raw[:-1],raw+b'\0',bytes([raw[0]^1])+raw[1:]):
                bad_h=g.restore(bad)
                if bad_h:g.free(bad_h);raise RuntimeError('malformed grid accepted')
            fresh=g.restore(raw)
            if not fresh:raise RuntimeError('grid restore')
            if g.state(fresh)!=data or g.stats(fresh)!=gs or not g.attach(fresh,owner.q.ctypes.data,len(owner.q)):
                g.free(fresh);raise RuntimeError('grid state or reattachment')
            old=owner.e;owner.e=fresh;g.free(old)
            if self.boundary.read(lib,h,end)!=before:raise RuntimeError('grid changed boundary')
            r['observed_grid']=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),stats=gs,quote_advances=0,exact=True)
        self.scanner_results.append(r);atomic_json(self.out/'scanner_recovery_receipt.json',self.scanner_results)
        print('WU32 R61 REHYDRATED',r,flush=True)
    def receipt(self):
        if len(self.scanner_results)!=len(self.at):raise RuntimeError('R61 missed checkpoint')
        return dict(super().receipt(),r61_scanner=self.scanner_results)
