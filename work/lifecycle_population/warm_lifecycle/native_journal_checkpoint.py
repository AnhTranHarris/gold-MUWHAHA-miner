"""Checkpoint the missing native H06 dispatch owners, stream execution facts
and callback arguments only between selected protected frontiers."""
import ctypes as C,hashlib,os
from .observer_checkpoint import ObserverCheckpoint
from . import observer_context as obs,component_checkpoint as entry
from run_control import atomic_json
from .contract_recovery import parent_state
from pathlib import Path
P=C.c_void_p;U=C.c_uint64;I=C.c_int
def bind(lib):
 def f(n,args,r=I):
  x=getattr(lib,n);x.argtypes=args;x.restype=r;return x
 return (f('hg_wu35_owner_export',[P,P,U],C.c_int64),f('hg_wu35_owner_restore',[P,P,U]),f('hg_wu35_trace_begin',[P,C.c_char_p,C.c_char_p]),f('hg_wu35_trace_end',[P]))
def save(p,data):
 tmp=p.with_suffix('.tmp')
 with tmp.open('wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
 os.replace(tmp,p);return dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
def export(exp,h):
 n=exp(h,None,0)
 if not 0<n<=32*1024*1024:raise RuntimeError(('WU35 native owner size',n))
 b=C.create_string_buffer(n)
 if exp(h,b,n)!=n:raise RuntimeError('WU35 native owner export')
 return b.raw
class NativeJournalCheckpoint(ObserverCheckpoint):
 def __init__(self,out,scope,terminal):
  super().__init__(out,scope,terminal);self.terminal=terminal;self.native_results=[];self.interval=None
 def after_block(self,lib,h,end,received,ns,corrective,protector,hold,correct,menus,pipeline,streaming):
  super().after_block(lib,h,end,received,ns,corrective,protector,hold,correct,menus,pipeline,streaming)
  if end not in self.at and end!=self.terminal:return
  exp,res,begin,stop=bind(lib)
  if self.interval is not None:
   if not stop(h):raise RuntimeError('WU35 stop fact stream')
  before=self.boundary.read(lib,h,end);data=export(exp,h)
  file=self.out/f'wu35_native_{end}.bin';m=save(file,data)
  raw=file.read_bytes();buf=C.create_string_buffer(raw,len(raw))
  if res(h,buf,len(raw)-1) or not res(h,buf,len(raw)) or export(exp,h)!=data:raise RuntimeError('WU35 native owner canonical recovery')
  ep,_,_=entry.bindings(lib);comp,cs=entry.export(ep,h)
  cm=save(self.out/f'wu35_component_{end}.bin',comp)
  context=obs.OWNER.ctx.state();qm=save(self.out/f'wu35_context_{end}.bin',context)
  if self.boundary.read(lib,h,end)!=before:raise RuntimeError('WU35 boundary changed')
  stats=(U*12)();f=lib.hg_wu35_journal_stats;f.argtypes=[P,P];f.restype=I
  if not f(h,stats):raise RuntimeError('WU35 journal stats')
  journals={}
  for ix,(key,width) in enumerate((('4d',40),('4e',44),('4f',176),('4f_paths',40))):
   count,sealed,resident=stats[3*ix:3*ix+3]
   disk=self.out/'h06_journals'/f'{key}.bin'
   if count!=sealed+resident or (disk.stat().st_size if disk.exists() else 0)!=sealed*width:raise RuntimeError('WU35 persisted journal shape')
   journals[key]=dict(rows=count,sealed=sealed,resident=resident,disk_bytes=sealed*width,resident_bytes=resident*width)
  parent=Path(os.environ['TL_WU35_PARENT'])/f'wu34_native_{end}.bin'
  old=parent.read_bytes();buf=C.create_string_buffer(old,len(old));f=lib.hg_wu35_compare_parent;f.argtypes=[P,P,U];f.restype=I
  if not f(h,buf,len(old)):raise RuntimeError('WU35 complete native owner differs from WU34')
  atomic_json(self.out/f'wu35_contract_{end}.json',parent_state(pipeline.u,obs.OWNER.ctx.base,end))
  x=dict(journals=journals,full_wu34_native_owner_exact=True,parent_owner_bytes=len(old),frontier=end,scope_sha256=self.scope,native_rows=cs['native_rows'],owner=m,component=cm,context=qm,observer_active_quotes=len(obs.OWNER.ctx.q),quote_advances=0)
  if self.interval is not None:
   st=self.interval
   x['interval']=dict(start=st,frames=f'wu35_frames_{st}.bin',calls=f'wu35_calls_{st}.bin')
  self.native_results.append(x);atomic_json(self.out/'native_journal_receipt.json',self.native_results)
  print('WU35 NATIVE DISPATCH REHYDRATED',x,flush=True)
  if end<self.terminal:
   self.interval=end
   if not begin(h,os.fsencode(self.out/f'wu35_frames_{end}.bin'),os.fsencode(self.out/f'wu35_calls_{end}.bin')):raise RuntimeError('WU35 start fact stream')
  else:self.interval=None
 def receipt(self):
  if len(self.native_results)!=len(self.at)+1:raise RuntimeError('WU35 native checkpoint missed')
  return dict(super().receipt(),native_dispatch=self.native_results)
