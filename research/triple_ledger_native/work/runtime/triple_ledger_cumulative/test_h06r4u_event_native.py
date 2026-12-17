"""Focused 4U regression using the complete repaired 4T native fixture."""
from pathlib import Path
import ast
W=Path(__file__).resolve().parent
p=W/'test_h06r4t_event_native.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec';env={'__file__':str(p)};exec(compile(tree,str(p),'exec'),env);s=env['s']
s=s.replace('engine_aovl_h06r4t_event.so','engine_aovl_h06r4u_event.so')
mark=" live4t=R61FillConsumer(new,h,raw/'month02.bin',month,n)";assert s.count(mark)==1
s=s.replace(mark,mark+"\n from h06r4u_event_connection import ContractEventConsumer,FitIdentity,FitState\n live4u=ContractEventConsumer(new,h,raw/'month02.bin',month,n)\n try:live4u.bind_native_bank(FitState(FitIdentity('source',(-1,0),'reference',(-1,0),'fixed',month,0),live4u.source.bank['fixed']));raise AssertionError('source bank admitted as native')\n except ValueError:pass")
mark=' cs,cr,report4u=connect_h06r4u_native(r61_receiver,o)';assert s.count(mark)==1
s=s.replace(mark," cs,cr,report4u=live4u.connect(r61_receiver,o)\n assert report4u['recipient_lanes']==30 and report4u['recipient_origins']==54 and report4u['original_fit_bindings']==108 and report4u['blocked_fits']==108\n from h06r4u_chronological_dispatch import verify_fold_plan\n report4u.update(verify_fold_plan(cr,3))\n assert report4u['native_fold_bindings']==108 and report4u['source_fold_bindings']==4 and report4u['blocked_fold_fits']==112 and not report4u['complete_native_frontier']")
s=s.replace("status='PASS_NATIVE_FILL_EVENT_4T'","status='PASS_NATIVE_CONTRACT_EVENT_4U'").replace('trace=report4t','trace=report4t,contract=report4u').replace('h06r4t_event_native_receipt.json','h06r4u_event_native_receipt.json')
exec(compile(s,str(W/'test_h06r4r_native.py'),'exec'))
