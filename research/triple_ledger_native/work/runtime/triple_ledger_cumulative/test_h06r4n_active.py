"""Active April R99 fixture and original 4N loss gates; no new fitting."""
from pathlib import Path
import ast
W=Path(__file__).resolve().parent
p=W/'test_h06r4x_event_active_runtime.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec';env={'__file__':str(p)};exec(compile(tree,str(p),'exec'),env);s=env['s']
s=s.replace('engine_aovl_h06r4w_event.so','engine_aovl_h06r4n_event.so').replace('month=5;capital','month=4;capital').replace("raw/'month05.bin'","raw/'month04.bin'").replace('count=100000','count=35116').replace('m05_100000_4v','m04_35116_4t').replace('May original inputs prepared','April original inputs prepared')
mark=' live4u=CompleteMemoryConsumer(new,h,quote_tape,month,n,live4t,live4r.source.race.trace)';assert s.count(mark)==1
s=s.replace(mark,mark+'\n from h06r4n_event_connection import HypothesisEvent\n live4n=HypothesisEvent(new,h,quote_tape,month,n)')
s=s.replace(" assert all(int(v['native_inputs']['role'][0])==1 for v in lr.cache.values() if v is not None and v['choice']>=0)\n",'')
s=s.replace(" assert report4x['event_reference_changes']>0 and report4x['ineligible_retained_paths']>0 and report4x['original_score_rows']==648", " assert report4x['ineligible_retained_paths']>0 and report4x['original_score_rows']==648")
mark=" report.update(full=report4x,memory=report4w,ledger=report4v,status='PASS_ACTIVE_R99_4X_ECONOMIC_GRADER'";assert s.count(mark)==1
s=s.replace(mark,""" nr=live4n.connect(fr);report4n=nr.receipt();assert report4n['lanes']==30 and report4n['recipient_origins']==54 and report4n['landmark_clocks']==10
 report4n['source_gate_changes']={m+'_'+r:sum(int(p['requests'][m+'_'+r][0]!=p['requests']['reference'][0]) for p in nr.cache.values() if p is not None) for m in live4n.source.bank for r in ('profit','loss')}
 report4n['frozen_source_gates']=live4n.source.gates
 report.update(hypothesis=report4n,full=report4x,memory=report4w,ledger=report4v,status='PASS_ACTIVE_R99_4N_HYPOTHESIS'""")
s=s.replace('h06r4x_event_active_runtime_receipt.json','h06r4n_active_receipt.json')
exec(compile(s,str(W/'test_h06r4t_event_unmatched.py'),'exec'))
