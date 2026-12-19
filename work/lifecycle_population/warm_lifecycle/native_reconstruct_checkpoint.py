"""Checkpoint the missing native H06 dispatch owners, stream execution facts
and callback arguments only between selected protected frontiers."""
import ctypes as C,hashlib,os
from .observer_checkpoint import ObserverCheckpoint
from . import observer_context as obs,component_checkpoint as entry
from run_control import atomic_json
P=C.c_void_p;U=C.c_uint64;I=C.c_int
def bind(lib):
 def f(n,args,r=I):
  x=getattr(lib,n);x.argtypes=args;x.restype=r;return x
 return (f('hg_wu34_owner_export',[P,P,U],C.c_int64),f('hg_wu34_owner_restore',[P,P,U]),f('hg_wu34_trace_begin',[P,C.c_char_p,C.c_char_p]),f('hg_wu34_trace_end',[P]))
def save(p,data):
 tmp=p.with_suffix('.tmp')
 with tmp.open('wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
 os.replace(tmp,p);return dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
def export(exp,h):
 n=exp(h,None,0)
 if not 0<n<=32*1024*1024:raise RuntimeError(('WU34 native owner size',n))
 b=C.create_string_buffer(n)
 if exp(h,b,n)!=n:raise RuntimeError('WU34 native owner export')
 return b.raw
class NativeReconstructCheckpoint(ObserverCheckpoint):
 def __init__(self,out,scope,terminal):
  super().__init__(out,scope,terminal);self.terminal=terminal;self.native_results=[];self.interval=None
 def after_block(self,lib,h,end,received,ns,corrective,protector,hold,correct,menus,pipeline,streaming):
  super().after_block(lib,h,end,received,ns,corrective,protector,hold,correct,menus,pipeline,streaming)
  if end not in self.at and end!=self.terminal:return
  exp,res,begin,stop=bind(lib)
  if self.interval is not None:
   if not stop(h):raise RuntimeError('WU34 stop fact stream')
  before=self.boundary.read(lib,h,end);data=export(exp,h)
  file=self.out/f'wu34_native_{end}.bin';m=save(file,data)
  raw=file.read_bytes();buf=C.create_string_buffer(raw,len(raw))
  if res(h,buf,len(raw)-1) or not res(h,buf,len(raw)) or export(exp,h)!=data:raise RuntimeError('WU34 native owner canonical recovery')
  ep,_,_=entry.bindings(lib);comp,cs=entry.export(ep,h)
  cm=save(self.out/f'wu34_component_{end}.bin',comp)
  context=obs.OWNER.ctx.state();qm=save(self.out/f'wu34_context_{end}.bin',context)
  if self.boundary.read(lib,h,end)!=before:raise RuntimeError('WU34 boundary changed')
  x=dict(frontier=end,scope_sha256=self.scope,native_rows=cs['native_rows'],owner=m,component=cm,context=qm,observer_active_quotes=len(obs.OWNER.ctx.q),quote_advances=0)
  if self.interval is not None:
   st=self.interval
   x['interval']=dict(start=st,frames=f'wu34_frames_{st}.bin',calls=f'wu34_calls_{st}.bin')
  self.native_results.append(x);atomic_json(self.out/'native_reconstruct_receipt.json',self.native_results)
  print('WU34 NATIVE DISPATCH REHYDRATED',x,flush=True)
  if end<self.terminal:
   self.interval=end
   if not begin(h,os.fsencode(self.out/f'wu34_frames_{end}.bin'),os.fsencode(self.out/f'wu34_calls_{end}.bin')):raise RuntimeError('WU34 start fact stream')
  else:self.interval=None
 def receipt(self):
  if len(self.native_results)!=len(self.at)+1:raise RuntimeError('WU34 native checkpoint missed')
  return dict(super().receipt(),native_dispatch=self.native_results)
