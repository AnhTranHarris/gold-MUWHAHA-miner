"""Ordinary 4N cumulative engine with original 4O transfer and grader."""
import sys
import run_ordinary_h06r4n_event as parent
src=parent.src
marker=" out=W/f'ordinary_h06r4n_event_m{month}_{n}_receipt.json'";assert src.count(marker)==1
src=src.replace(marker,""" from h06r4o_runtime_connection import connect_h06r4o
 full_hypothesis_receiver,result['h06r4o']=connect_h06r4o(hypothesis_receiver,verify_source=True)
 out=W/f'ordinary_h06r4o_event_m{month}_{n}_receipt.json'""")
def run(states=(),*,memory_states=(),month=None,quotes=None):
 argv=sys.argv[:]
 if month is not None:sys.argv=[str(parent.parent.path),str(month),str(-1 if quotes is None else quotes)]
 elif quotes is not None:raise ValueError('quote count requires month')
 e={'__file__':str(parent.parent.path),'__name__':'__main__','prior_memory_states':tuple(memory_states),'prior_hypothesis_states':tuple(states)}
 try:exec(compile(src,str(parent.parent.path),'exec'),e)
 finally:sys.argv=argv
 return e['result'],e['memory_receiver'],e['full_contract_receiver'],e['hypothesis_receiver'],e['full_hypothesis_receiver']
if __name__=='__main__':run()
