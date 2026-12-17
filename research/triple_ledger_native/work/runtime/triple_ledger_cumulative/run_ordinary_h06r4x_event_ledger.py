"""Cumulative 4V event wiring; retain 4U native engine and later consumers."""
from pathlib import Path
import ast
W=Path(__file__).resolve().parent
p=W/'run_ordinary_h06r4x_event_contract.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec';env={'__file__':str(p)};exec(compile(tree,str(p),'exec'),env);src=env['src'];path=env['path']
mark=' from h06r4u_event_connection import ContractEventConsumer\n live4u=ContractEventConsumer(new,h,source_tape,month,n)';assert src.count(mark)==1
src=src.replace(mark,' from h06r4v_event_connection import LedgerEventConsumer\n live4u=LedgerEventConsumer(new,h,source_tape,month,n,live4t,live4r.source.race.trace)')
mark=" ledger_contract_source,ledger_contract_receiver,result['h06r4v']=connect_h06r4v_native(contract_receiver,trace_source,r61_trace)";assert src.count(mark)==1
src=src.replace(mark," ledger_contract_source,ledger_contract_receiver,result['h06r4v']=live4u.connect_ledger(contract_receiver,trace_source,r61_trace)\n from h06r4v_chronological_dispatch import verify_native_folds,verify_native_score\n result['h06r4v'].update(verify_native_folds(ledger_contract_receiver))\n result['h06r4v']['native_score_checks']=verify_native_score(ledger_contract_receiver)")
src=src.replace('ordinary_h06r4x_event_contract_m{month}_{n}_receipt.json','ordinary_h06r4x_event_ledger_m{month}_{n}_receipt.json')
exec(compile(src,str(path),'exec'),{'__file__':str(path),'__name__':'__main__'})
