"""Additive 4B policy candidate, with all inherited ordinary consumers."""
import sys,json
from pathlib import Path
import run_ordinary_h06r4o_event as parent
src=parent.src.replace('engine_aovl_h06r4n_event.so','engine_aovl_h06r4b_event.so')
mark=' live4n=HypothesisEvent(new,h,source_tape,month,n,prior_hypothesis_states)';assert src.count(mark)==1
src=src.replace(mark,mark+'\n from h06r4b_native_folds import NativePolicyEvent,NativeReceiver,untrained_states\n live4b=NativePolicyEvent(new,h,source_tape,month,n,states=tuple(untrained_states(month)))')
mark=" out=W/f'ordinary_h06r4o_event_m{month}_{n}_receipt.json'";assert src.count(mark)==1
src=src.replace(mark,""" result['h06r4b_observer']=live4b.verify_natural()
 receiver4b=NativeReceiver(full_hypothesis_receiver,live4b);result['h06r4b_policy']=receiver4b.consume()
 result['h06r4b_native_state']=receiver4b.consume_native()
 assert result['h06r4b_native_state']['state_origins']==54
 if month<9:
  groups=blocked=plans=0
  for lane,origin in receiver4b.live.states:
   fold=receiver4b.fold(lane,origin,month+1);groups+=fold.groups;plans+=1
   try:fold.fit();raise AssertionError('training lock failed')
   except PermissionError:blocked+=1
  result['h06r4b_fold']=dict(plans=plans,argument_groups=groups,blocked=blocked)
  assert plans==blocked==54
 assert result['h06r4b_policy']['lanes']==30 and result['h06r4b_policy']['recipient_origins']==54
 (W/f'h06r4b_state_m{month}_{n}_scores.json').write_text(json.dumps(receiver4b.scores,indent=2))
 out=W/f'ordinary_h06r4b_state_m{month}_{n}_receipt.json'""")
def run(month=2,quotes=30000):
 argv=sys.argv[:];sys.argv=[str(parent.parent.parent.path),str(month),str(quotes)]
 e={'__file__':str(parent.parent.parent.path),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':()}
 try:exec(compile(src,e['__file__'],'exec'),e)
 finally:sys.argv=argv
 return e['result'],e['receiver4b']
if __name__=='__main__':run(*(map(int,sys.argv[1:]) if len(sys.argv)>1 else (2,30000)))
