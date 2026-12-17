"""Nonempty original 4N event runtime with full 4O consumer and untrained states."""
from pathlib import Path
import ast
W=Path(__file__).resolve().parent;p=W/'test_h06r4n_event_native.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec';env={'__file__':str(p)};exec(compile(tree,str(p),'exec'),env);s=env['s'];marker=" report4n=nr.receipt();report4n.update(";assert s.count(marker)==1
s=s.replace(marker,""" from h06r4o_runtime_connection import connect_h06r4o
 full_hypothesis,report4o=connect_h06r4o(nr,verify_source=True)
 assert report4o['lanes']==30 and report4o['recipient_origins']==54 and report4o['source_recipient_bindings']==270
 assert report4o['matured_paths']==nr.stats['matured_paths'] and report4o['native_state_paths']>0 and report4o['score_rows']==1620 and report4o['native_state_score_rows']==1620
 (W/'h06r4o_native_policy_atlas.json').write_text(json.dumps(dict(reference=full_hypothesis.score_records,native=full_hypothesis.state_score_records,atlas=full_hypothesis.atlas_records,source=[full_hypothesis.source_summary(*k) for k in full_hypothesis.source_routes]),indent=2,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v)))))
 report4n=nr.receipt();report4n.update(""")
# Avoid overwriting immutable 4N focused score file and receipt.
s=s.replace("(W/'h06r4n_native_policy_scores.json').write_text(json.dumps(dict(reference=nr.score_rows(),native=nr.native_score_rows()),indent=2))","assert nr.score_rows() and nr.native_score_rows()")
s=s.replace('json.dumps(result,indent=2)',"json.dumps(result,indent=2,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v))))").replace('json.dumps(result)','json.dumps(result,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v))))')
s=s.replace('PASS_4N_NATIVE_HYPOTHESIS_EVENT','PASS_4O_NATIVE_FULL_HYPOTHESIS_TRANSFER').replace('hypothesis=report4n','hypothesis=report4n,full_hypothesis=report4o').replace('h06r4n_event_native_receipt.json','h06r4o_native_receipt.json')
exec(compile(s,str(W/'test_h06r4r_native.py'),'exec'))
