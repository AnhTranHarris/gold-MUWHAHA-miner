"""Cumulative 4T fill-time trace, preserving all previous driver transforms."""
from pathlib import Path
import ast
W=Path(__file__).resolve().parent
path=W/'run_ordinary_h06r4x_event_transfer.py'
src=path.read_text();chain=[]
while path.name!='run_ordinary_lifecycle.py':
    chain.append(path.name);tree=ast.parse(src);last=tree.body.pop()
    assert isinstance(last,ast.Expr) and isinstance(last.value,ast.Call) and last.value.func.id=='exec'
    c=last.value.args[0];assert c.func.id=='compile'
    env={'__file__':str(path)};exec(compile(tree,str(path),'exec'),env)
    src=env['src'];path=Path(eval(compile(ast.Expression(c.args[1]),str(path),'eval'),env));assert path.parent==W and len(chain)<5
# The 4R wrapper itself expands the historical wrappers. Never discard them.
assert src.count('engine_aovl_h06r4r_event.so')==1
src=src.replace('engine_aovl_h06r4r_event.so','engine_aovl_h06r4t_event.so')
mark=" live4s=TransferEventConsumer(live4r.source,live4r.journal);live4r.sink=live4s.receive";assert src.count(mark)==1
src=src.replace(mark,mark+"\n from h06r4t_event_connection import R61FillConsumer,verify_downstream\n live4t=R61FillConsumer(new,h,source_tape,month,n)")
mark=" r61_trace,r61_receiver,result['h06r4t']=connect_h06r4t_native(new,h,book_inputs,source_tape,month,n-1)";assert src.count(mark)==1
src=src.replace(mark," r61_trace,r61_receiver,result['h06r4t']=live4t.connect(book_inputs,n-1)")
mark=" ledger_contract_source,ledger_contract_receiver,result['h06r4v']=connect_h06r4v_native(contract_receiver,trace_source,r61_trace)";assert src.count(mark)==1
src=src.replace(mark,mark+"\n result['h06r4t'].update(verify_downstream(r61_trace,ledger_contract_receiver))")
src=src.replace('ordinary_h06r4x_event_transfer_m{month}_{n}_receipt.json','ordinary_h06r4x_event_trace_m{month}_{n}_receipt.json')
exec(compile(src,str(path),'exec'),{'__file__':str(path),'__name__':'__main__'})
