"""Cumulative 4U native event contract, retaining every 4T and earlier consumer."""
from pathlib import Path
import ast
W=Path(__file__).resolve().parent
p=W/'run_ordinary_h06r4x_event_trace.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec';env={'__file__':str(p)};exec(compile(tree,str(p),'exec'),env);src=env['src'];path=env['path']
assert src.count('engine_aovl_h06r4t_event.so')==1
src=src.replace('engine_aovl_h06r4t_event.so','engine_aovl_h06r4u_event.so')
mark=' live4t=R61FillConsumer(new,h,source_tape,month,n)';assert src.count(mark)==1
src=src.replace(mark,mark+'\n from h06r4u_event_connection import ContractEventConsumer\n live4u=ContractEventConsumer(new,h,source_tape,month,n)')
mark=" contract_source,contract_receiver,result['h06r4u']=connect_h06r4u_native(r61_receiver,candidate[1])";assert src.count(mark)==1
src=src.replace(mark," contract_source,contract_receiver,result['h06r4u']=live4u.connect(r61_receiver,candidate[1])")
src=src.replace('ordinary_h06r4x_event_trace_m{month}_{n}_receipt.json','ordinary_h06r4x_event_contract_m{month}_{n}_receipt.json')
exec(compile(src,str(path),'exec'),{'__file__':str(path),'__name__':'__main__'})
