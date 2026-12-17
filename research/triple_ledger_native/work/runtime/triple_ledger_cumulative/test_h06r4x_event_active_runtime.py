"""Active May 4V profit policy transferred into original 4X diagnostic."""
from pathlib import Path
import ast
W=Path(__file__).resolve().parent
p=W/'test_h06r4w_active_teacher_runtime.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec';env={'__file__':str(p)};exec(compile(tree,str(p),'exec'),env);s=env['s']
mark=" report.update(memory=report4w,ledger=report4v,status='PASS_ACTIVE_R99_MEMORY_NATIVE'";assert s.count(mark)==1
s=s.replace(mark,"""
 from h06r4x_runtime_connection import connect_h06r4x_event
 fs,fr,report4x=connect_h06r4x_event(mr,o)
 assert report4x['recipient_lanes']==30 and report4x['recipient_origins']==54 and report4x['eligible_event_paths']==report4v['matured_paths']
 assert report4x['event_reference_changes']>0 and report4x['ineligible_retained_paths']>0 and report4x['original_score_rows']==648
 report.update(full=report4x,memory=report4w,ledger=report4v,status='PASS_ACTIVE_R99_4X_ECONOMIC_GRADER'""")
s=s.replace('h06r4w_active_teacher_runtime_receipt.json','h06r4x_event_active_runtime_receipt.json')
exec(compile(s,str(W/'test_h06r4t_event_unmatched.py'),'exec'))
