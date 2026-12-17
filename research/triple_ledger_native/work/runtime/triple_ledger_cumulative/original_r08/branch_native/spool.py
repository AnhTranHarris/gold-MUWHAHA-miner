"""Bounded, restartable inference-only storage. No raw ticks are duplicated."""
from pathlib import Path
import json,os,numpy as np
class Spool:
 def __init__(self,folder,identity):
  self.d=Path(folder);self.d.mkdir(exist_ok=True,parents=True);self.p=self.d/'progress.json'
  self.s=json.loads(self.p.read_text()) if self.p.exists() else dict(identity=identity,stage={},arrays={})
  assert self.s['identity']==identity
  for p in self.d.glob('*.dat'):
   m=self.s['arrays'].get(p.stem)
   if m is None:p.unlink()
   else:
    with p.open('r+b') as f:f.truncate(int(np.prod(m['shape']))*np.dtype(m['dtype']).itemsize)
 def progress(self,stage):return self.s['stage'].get(stage,0)
 def append(self,stage,end,items):
  for k,x in items.items():
   x=np.ascontiguousarray(x);m=self.s['arrays'].get(k)
   if m is None:m=dict(shape=[0]+list(x.shape[1:]),dtype=x.dtype.str,offset=0);self.s['arrays'][k]=m
   assert m['dtype']==x.dtype.str and m['shape'][1:]==list(x.shape[1:]),(k,m,x.shape,x.dtype)
   if k in ('off7','off9','h7off','offE'):
    x=x+m['offset'];m['offset']=int(x[-1]);x=x[1:] if m['shape'][0] else x
   with (self.d/(k+'.dat')).open('ab') as f:x.tofile(f)
   m['shape'][0]+=len(x)
  self.s['stage'][stage]=end;t=self.p.with_suffix('.tmp');t.write_text(json.dumps(self.s));os.replace(t,self.p)
 def get(self,k):
  m=self.s['arrays'][k];shape=tuple(m['shape']);return np.memmap(self.d/(k+'.dat'),mode='r',dtype=m['dtype'],shape=shape) if np.prod(shape) else np.empty(shape,m['dtype'])
