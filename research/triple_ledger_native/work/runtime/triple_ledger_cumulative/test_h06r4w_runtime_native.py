from pathlib import Path
import ast
W=Path(__file__).resolve().parent
p=W/'test_h06r4w_event_native.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec';env={'__file__':str(p)};exec(compile(tree,str(p),'exec'),env);s=env['s']
s=s.replace('from h06r4w_event_connection import MemoryEventConsumer','from h06r4w_runtime_connection import CompleteMemoryConsumer').replace('live4u=MemoryEventConsumer(','live4u=CompleteMemoryConsumer(')
mark=' from h06r4w_event_dispatch import connect_observed_bindings\n report4w.update(connect_observed_bindings(mr))';assert s.count(mark)==1
s=s.replace(mark,"\n assert report4w['native_fold_plans']==54 and report4w['native_teacher_plans']==54 and report4w['missing_native_prior_teacher_plans']==54\n assert report4w['request_links']==2*report4w['matured_paths'] and report4w['latency_grade_checks']==6*report4w['matured_paths']\n assert report4w['native_bank_reads']==0")
s=s.replace('h06r4w_event_candidate_receipt.json','h06r4w_runtime_native_receipt.json')
exec(compile(s,str(W/'test_h06r4r_native.py'),'exec'))
