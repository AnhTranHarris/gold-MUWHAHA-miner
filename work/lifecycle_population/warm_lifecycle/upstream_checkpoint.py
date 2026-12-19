from .cooperative_checkpoint import CooperativeCheckpoint
from . import upstream_recovery as up,observer_context as obs
from run_control import atomic_json
class UpstreamCheckpoint(CooperativeCheckpoint):
 def after_block(self,lib,h,end,received,ns,corrective,protector,hold,correct,menus,pipeline,streaming):
  super().after_block(lib,h,end,received,ns,corrective,protector,hold,correct,menus,pipeline,streaming)
  if end not in self.at and end!=self.terminal:return
  x=up.save(self.out,pipeline,obs.OWNER.ctx.base,end,self.terminal)
  if end<self.terminal:
   from .downstream_owner_checkpoint import line
   projection=up.checkpoint_projections(pipeline.r.source.q[:end],obs.OWNER.ctx.active,end)
   (self.out/f'wu37_projection_{end}.json').write_bytes(line(projection))
  self.native_results[-1]['upstream']=x
  atomic_json(self.out/'native_journal_receipt.json',self.native_results)

class BenchmarkCheckpoint:
 """Time the complete ordinary runtime without repeated checkpoint QC.
 Entry and downstream specialist calls, report generation, and the native
 received-archive barrier are unchanged. No recovery claim from this mode."""
 def __init__(self,out,scope,terminal):self.terminal=terminal
 def after_block(self,*args):pass
 def receipt(self):return dict(benchmark_only=True,recovery_validation=False)
