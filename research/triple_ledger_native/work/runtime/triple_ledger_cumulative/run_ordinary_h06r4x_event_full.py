from pathlib import Path
import ast,sys
W=Path(__file__).resolve().parent
p=W/'run_ordinary_h06r4x_event_memory.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.If);env={'__file__':str(p),'__name__':'_4x_parent'};exec(compile(tree,str(p),'exec'),env);src=env['src'];path=env['path']
mark=" from h06r4x_pretraining import connect_h06r4x_native\n full_contract_source,full_contract_receiver,result['h06r4x']=connect_h06r4x_native(memory_receiver,candidate[1])";assert src.count(mark)==1
src=src.replace(mark," from h06r4x_runtime_connection import connect_h06r4x_event\n full_contract_source,full_contract_receiver,result['h06r4x']=connect_h06r4x_event(memory_receiver,candidate[1])")
src=src.replace('ordinary_h06r4x_event_memory_m{month}_{n}_receipt.json','ordinary_h06r4x_event_full_m{month}_{n}_receipt.json')
def run_with_prior_memory_states(states=(),*,month=None,quotes=None):
    argv=sys.argv[:]
    if month is not None:sys.argv=[str(path),str(month),str(-1 if quotes is None else quotes)]
    elif quotes is not None:raise ValueError('quote count requires month')
    e={'__file__':str(path),'__name__':'__main__','prior_memory_states':tuple(states)}
    try:exec(compile(src,str(path),'exec'),e)
    finally:sys.argv=argv
    return e['result'],e['memory_receiver'],e['full_contract_receiver']
if __name__=='__main__':run_with_prior_memory_states()
