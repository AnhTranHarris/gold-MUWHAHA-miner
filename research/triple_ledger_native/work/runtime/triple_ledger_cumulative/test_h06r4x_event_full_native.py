from pathlib import Path
import ast
W=Path(__file__).resolve().parent
p=W/'test_h06r4w_runtime_native.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec';env={'__file__':str(p)};exec(compile(tree,str(p),'exec'),env);s=env['s']
mark=' assert report4w[\'native_bank_reads\']==0';assert s.count(mark)==1
s=s.replace(mark,mark+"""
 from h06r4x_runtime_connection import connect_h06r4x_event,verify_source_pins
 fs,fr,report4x=connect_h06r4x_event(mr,o,verify_source=True)
 assert report4x['recipient_lanes']==30 and report4x['recipient_origins']==54
 assert report4x['eligible_event_paths']==657 and report4x['native_paths']==1042 and report4x['ineligible_retained_paths']==385
 assert report4x['source_connections']==120 and report4x['original_score_rows']==648 and report4x['native_isolated_equity_rows']==108
 report4x.update(verify_source_pins())
""")
s=s.replace("status='PASS_NATIVE_MEMORY_EVENT_4W'","status='PASS_4X_NATIVE_EVENT_ECONOMIC_GRADER'").replace('memory=report4w','memory=report4w,full=report4x').replace('h06r4w_runtime_native_receipt.json','h06r4x_event_full_native_receipt.json')
exec(compile(s,str(W/'test_h06r4r_native.py'),'exec'))
