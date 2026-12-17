"""Active April original 4N loss gates transferred into 4O."""
from pathlib import Path
import ast
W=Path(__file__).resolve().parent;p=W/'test_h06r4n_active.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec';env={'__file__':str(p)};exec(compile(tree,str(p),'exec'),env);s=env['s'];marker=' report.update(hypothesis=report4n,full=report4x';assert s.count(marker)==1
s=s.replace(marker,""" from h06r4o_runtime_connection import connect_h06r4o
 full_hypothesis,report4o=connect_h06r4o(nr,verify_source=True)
 assert report4o['lanes']==30 and report4o['recipient_origins']==54 and report4o['changed_policy_requests']>0 and report4o['source_recipient_bindings']==270
 report.update(full_hypothesis=report4o,hypothesis=report4n,full=report4x""")
s=s.replace('PASS_ACTIVE_R99_4N_HYPOTHESIS','PASS_ACTIVE_R99_4O_FULL_HYPOTHESIS_TRANSFER').replace('h06r4n_active_receipt.json','h06r4o_active_receipt.json')
exec(compile(s,str(W/'test_h06r4t_event_unmatched.py'),'exec'))
