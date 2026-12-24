"""Current-only source QC interface. Full research outputs remain explicit."""
import hashlib,inspect,os,struct,textwrap
from pathlib import Path
import numpy as np

class CountedOfferJournal:
    def __init__(self):self.n=0;self.last=-1
    def append(self,row):
        d=int(row['d'])
        if d<=self.last:raise RuntimeError('nonchronological source receipt')
        self.last=d;self.n+=1
    def __len__(self):return self.n
    def __iter__(self):raise RuntimeError('operational replay cannot reconstruct offer history')
    @property
    def retained_bytes(self):return 0

class OperationalQC:
    def __init__(self,path):
        self.path=Path(path);self.n=0;self.selected=0;self.done=False
        self.h=hashlib.sha256() if os.getenv('TL_OPERATIONAL_WITNESS')=='1' else None
    def append(self,row):
        if self.done or len(row)!=18:raise RuntimeError('source receipt state')
        self.n+=1;self.selected+=row[1]>=0
        if self.h is not None:self.h.update(struct.pack('<18d',*row))
    def __len__(self):return self.n
    def finish(self):
        if self.done:raise RuntimeError('source receipt already sealed')
        self.done=True
        if self.h is not None:self.path.with_suffix(self.path.suffix+'.witness').write_text(f'{self.n*144} {self.h.hexdigest()}\n')
    def close(self):pass

def current_observer(live):
    original=live.CooperativeEntry;code=textwrap.dedent(inspect.getsource(original.__call__))
    old="    self.counts['callbacks']+=1";assert code.count(old)==1
    code=code.replace(old,"""    if k!=self.counts['callbacks'] or d<=self.last_decision:raise RuntimeError('nonchronological joint source observer')
    if self.additional is not None:raise RuntimeError('operational additional research consumer unavailable')
    self.last_decision=d;self.frontiers[0].fill(-1);self.decisions[0].fill(UNAVAILABLE);k=0
    self.counts['callbacks']+=1""")
    ns=original.__call__.__globals__;methods={};exec(compile(code,'operational_current_joint_observer','exec'),ns,methods)
    class Current(original):
        def __init__(self,n,*args,**kwargs):super().__init__(1,*args,**kwargs);self.last_decision=-1
        __call__=methods['__call__']
        def grow_storage(self,n):pass
    live.CooperativeEntry=Current
