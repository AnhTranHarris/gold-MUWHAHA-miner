"""Ordinary cumulative runtime with additive original 4N event and fold consumers."""
from pathlib import Path
import sys
import run_ordinary_h06r4x_event_full as parent
W=Path(__file__).resolve().parent
src=parent.src.replace('engine_aovl_h06r4w_event.so','engine_aovl_h06r4n_event.so')
mark=' for prior_state in prior_memory_states:live4u.bind_memory_bank(prior_state)';assert src.count(mark)==1
src=src.replace(mark,mark+"\n from h06r4n_event_connection import HypothesisEvent\n live4n=HypothesisEvent(new,h,source_tape,month,n,prior_hypothesis_states)")
mark=" full_contract_source,full_contract_receiver,result['h06r4x']=connect_h06r4x_event(memory_receiver,candidate[1])";assert src.count(mark)==1
src=src.replace(mark,mark+'''
 hypothesis_receiver=live4n.connect(full_contract_receiver)
 result['h06r4n']=hypothesis_receiver.receipt()
 if month<9:
  fold_count=blocked=0
  for key in hypothesis_receiver.histories:
   for origin in ('own','peer'):
    if origin=='peer' and key[2]<0:continue
    if not hypothesis_receiver.origin_rows(key,origin):continue
    plan=hypothesis_receiver.fold(key,origin,month+1);fold_count+=1
    try:plan.fit();raise AssertionError('training lock failed')
    except PermissionError:blocked+=1
  result['h06r4n'].update(fold_bindings=fold_count,blocked_fits=blocked)
''')
src=src.replace('ordinary_h06r4x_event_full_m{month}_{n}_receipt.json','ordinary_h06r4n_event_m{month}_{n}_receipt.json')
def run(states=(),*,memory_states=(),month=None,quotes=None):
 argv=sys.argv[:]
 if month is not None:sys.argv=[str(parent.path),str(month),str(-1 if quotes is None else quotes)]
 elif quotes is not None:raise ValueError('quote count requires month')
 e={'__file__':str(parent.path),'__name__':'__main__','prior_memory_states':tuple(memory_states),'prior_hypothesis_states':tuple(states)}
 try:exec(compile(src,str(parent.path),'exec'),e)
 finally:sys.argv=argv
 return e['result'],e['memory_receiver'],e['full_contract_receiver'],e['hypothesis_receiver']
if __name__=='__main__':run()
