from pathlib import Path
import ast
W=Path(__file__).resolve().parent
p=W/'test_h06r4v_event_native.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec';env={'__file__':str(p)};exec(compile(tree,str(p),'exec'),env);s=env['s']
s=s.replace('engine_aovl_h06r4u_event.so','engine_aovl_h06r4w_event.so').replace('from h06r4v_event_connection import LedgerEventConsumer','from h06r4w_event_connection import MemoryEventConsumer').replace('live4u=LedgerEventConsumer(','live4u=MemoryEventConsumer(')
mark=" report4v['native_score_checks']=verify_native_score(lr)";assert s.count(mark)==1
s=s.replace(mark,mark+'\n ms,mr,report4w=live4u.connect_memory(lr)\n from h06r4w_event_dispatch import connect_observed_bindings\n report4w.update(connect_observed_bindings(mr))\n assert report4w[\'observed_fit_bindings\']==54 and report4w[\'blocked_fits\']==54\n assert report4w[\'recipient_lanes\']==30 and report4w[\'matured_paths\']>0')
s=s.replace("status='PASS_NATIVE_LEDGER_EVENT_4V'","status='PASS_NATIVE_MEMORY_EVENT_4W'").replace('ledger=report4v','ledger=report4v,memory=report4w').replace('h06r4v_event_native_receipt.json','h06r4w_event_candidate_receipt.json')
exec(compile(s,str(W/'test_h06r4r_native.py'),'exec'))
