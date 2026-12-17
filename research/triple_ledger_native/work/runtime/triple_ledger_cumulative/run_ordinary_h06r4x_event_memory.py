from pathlib import Path
import ast
W=Path(__file__).resolve().parent
p=W/'run_ordinary_h06r4x_event_ledger.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec';env={'__file__':str(p)};exec(compile(tree,str(p),'exec'),env);src=env['src'];path=env['path']
assert src.count('engine_aovl_h06r4u_event.so')==1
src=src.replace('engine_aovl_h06r4u_event.so','engine_aovl_h06r4w_event.so')
mark=' from h06r4v_event_connection import LedgerEventConsumer\n live4u=LedgerEventConsumer(';assert src.count(mark)==1
src=src.replace(mark,' from h06r4w_runtime_connection import CompleteMemoryConsumer\n live4u=CompleteMemoryConsumer(')
mark=" memory_source,memory_receiver,result['h06r4w']=connect_h06r4w_native(ledger_contract_receiver)";assert src.count(mark)==1
src=src.replace(mark," memory_source,memory_receiver,result['h06r4w']=live4u.connect_memory(ledger_contract_receiver)")
src=src.replace('ordinary_h06r4x_event_ledger_m{month}_{n}_receipt.json','ordinary_h06r4x_event_memory_m{month}_{n}_receipt.json')
# Explicit programmatic state handoff for a future authorized prior fold. The
# normal CLI receives no trained native state. No training is performed here.
mark=' live4u=CompleteMemoryConsumer(new,h,source_tape,month,n,live4t,live4r.source.race.trace)';assert src.count(mark)==1
src=src.replace(mark,mark+'\n for prior_state in prior_memory_states:live4u.bind_memory_bank(prior_state)')
def run_with_prior_memory_states(states=(),*,month=None,quotes=None):
    """Return the matured memory receiver for original lazy fold dispatch.
    No fitting; caller supplies only authorized prior states, or none.
    Receiver read/fold methods use retained Python records after engine close.
    """
    import sys
    argv=sys.argv[:]
    if month is not None:sys.argv=[str(path),str(month),str(-1 if quotes is None else quotes)]
    elif quotes is not None:raise ValueError('quote count requires month')
    execution={'__file__':str(path),'__name__':'__main__','prior_memory_states':tuple(states)}
    try:exec(compile(src,str(path),'exec'),execution)
    finally:sys.argv=argv
    return execution['result'],execution['memory_receiver']
if __name__=='__main__':run_with_prior_memory_states()
