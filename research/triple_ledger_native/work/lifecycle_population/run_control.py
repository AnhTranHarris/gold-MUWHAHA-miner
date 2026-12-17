"""Durable progress + cooperative pause without destroying native state.

At a committed native-block boundary a pause retains the original Python and
C++ process, callbacks, learner, ledger, open positions and clocks in memory.
This is NOT serialization or a promise that the execution host stays alive.
A terminated process requires verified replay from the pinned source.
"""
from pathlib import Path
import json,os,time,uuid,hashlib,platform,sys,importlib.metadata

def atomic_json(path,data):
    path=Path(path);tmp=path.with_name(path.name+'.tmp')
    with tmp.open('w') as f:
        json.dump(data,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)
    fd=os.open(path.parent,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)

def pin_sources(root,paths):
    h={}
    for x in sorted(set(Path(p).resolve() for p in paths)):
        if not x.is_file():raise FileNotFoundError(x)
        with x.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
        h[str(x.relative_to(root)) if x.is_relative_to(root) else str(x)]=sha
    return h

def scope(root,*,tape,mode,config,files):
    return dict(schema=2,tape=tape,mode=mode,config=config,
                sources=pin_sources(root,files),platform=platform.platform(),python=sys.version,
                versions={p:importlib.metadata.version(p) for p in ('numpy','scipy','torch','scikit-learn','numba','lightgbm')})

class RunControl:
    def __init__(self,out):
        self.out=Path(out);self.id=uuid.uuid4().hex;self.frontier=0
        self.pause_at=int(os.getenv('TL_PAUSE_AT','0'));self.pause_used=False
        self.publish('running')
    def publish(self,status,**extra):
        atomic_json(self.out/'control.json',dict(status=status,run_id=self.id,pid=os.getpid(),
            received=self.frontier,native_state='in_process_only',**extra))
    def checkpoint(self,progress):
        self.frontier=int(progress['received'])
        atomic_json(self.out/'progress.json',progress)
        if (self.out/'STOP').exists():
            self.publish('stopping');raise InterruptedError('Controlled stop at committed native frontier')
        if self.pause_at and not self.pause_used and self.frontier>=self.pause_at:
            self.pause_used=True;(self.out/'PAUSE').touch()
        if (self.out/'PAUSE').exists():
            self.publish('paused')
            while (self.out/'PAUSE').exists():
                if (self.out/'STOP').exists():
                    self.publish('stopping');raise InterruptedError('Controlled stop while paused')
                time.sleep(.25)
        self.publish('running')
    def finish(self,engineering):
        self.publish('engineering_complete' if engineering else 'month_complete')
    def failed(self,exc):
        self.publish('stopped' if isinstance(exc,InterruptedError) else 'failed',error=type(exc).__name__)
