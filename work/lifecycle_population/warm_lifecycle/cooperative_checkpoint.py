from .native_journal_checkpoint import NativeJournalCheckpoint
from .observer_context import OWNER as unused
from . import observer_context as obs,cooperative_recovery as coop
from run_control import atomic_json
class CooperativeCheckpoint(NativeJournalCheckpoint):
 def after_block(self,lib,h,end,received,ns,corrective,protector,hold,correct,menus,pipeline,streaming):
  super().after_block(lib,h,end,received,ns,corrective,protector,hold,correct,menus,pipeline,streaming)
  if end not in self.at and end!=self.terminal:return
  x=coop.save_state(self.out,pipeline,obs.OWNER.ctx.base,end,obs.OWNER.ctx.time(end-1),self.terminal)
  self.native_results[-1]['cooperative']=x
  atomic_json(self.out/'native_journal_receipt.json',self.native_results)
