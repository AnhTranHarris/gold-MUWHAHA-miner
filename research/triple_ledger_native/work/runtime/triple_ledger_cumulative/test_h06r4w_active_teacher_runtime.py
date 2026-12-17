"""May active R99 and nonempty historical teacher witness for native 4W memory."""
from pathlib import Path
import ast
W=Path(__file__).resolve().parent
p=W/'test_h06r4v_event_active_r99.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec';env={'__file__':str(p)};exec(compile(tree,str(p),'exec'),env);s=env['s']
s=s.replace('engine_aovl_h06r4u_event.so','engine_aovl_h06r4w_event.so').replace('from h06r4v_event_connection import LedgerEventConsumer','from h06r4w_runtime_connection import CompleteMemoryConsumer').replace('live4u=LedgerEventConsumer(','live4u=CompleteMemoryConsumer(')
mark=" report.update(ledger=report4v,status='PASS_ACTIVE_R99_LEDGER_NATIVE'";assert s.count(mark)==1
s=s.replace(mark,""" ms,mr,report4w=live4u.connect_memory(lr)
 assert report4w['recipient_lanes']==30 and report4w['matured_paths']>0
 assert report4w['request_links']==2*report4w['matured_paths'] and report4w['latency_grade_checks']==6*report4w['matured_paths']
 assert report4w['native_fold_plans']==54 and report4w['missing_native_prior_teacher_plans']==54
 assert report4w['native_bank_reads']==0
 report.update(memory=report4w,ledger=report4v,status='PASS_ACTIVE_R99_MEMORY_NATIVE'""")
s=s.replace('h06r4v_event_active_r99_receipt.json','h06r4w_active_teacher_runtime_receipt.json')
exec(compile(s,str(W/'test_h06r4t_event_unmatched.py'),'exec'))
