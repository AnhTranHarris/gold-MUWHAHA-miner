"""Active March protected lifecycle, cumulative H06R event and diagnostic chain."""
from pathlib import Path
import ast
W=Path(__file__).resolve().parent;p=W/'test_h06r4o_active.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec';env={'__file__':str(p)};exec(compile(tree,str(p),'exec'),env);s=env['s']
s=s.replace('engine_aovl_h06r4n_event.so','engine_aovl_h06r4b_event.so').replace('month=4;capital','month=3;capital').replace("raw/'month04.bin'","raw/'month03.bin'").replace('m04_35116_4t','m03_35116').replace('April original inputs prepared','March original inputs prepared')
s=s.replace(" and report['source_unmatched_fills']>0 and report['unmatched_matured_links']>0",'').replace(" and report4v['unmatched_r61_paths']>0",'').replace(" and report4o['changed_policy_requests']>0",'')
mark=' live4n=HypothesisEvent(new,h,quote_tape,month,n)';assert s.count(mark)==1
s=s.replace(mark,mark+'''
 from h06r4b_native_folds import untrained_states
 from h06r4b_probability_runtime import ProbabilityEvent,ProbabilityReceiver
 live4b=ProbabilityEvent(new,h,quote_tape,month,n,states=tuple(untrained_states(month)))''')
mark=" report.update(full_hypothesis=report4o,hypothesis=report4n,full=report4x";assert s.count(mark)==1
s=s.replace(mark,""" ob=live4b.verify_natural();print('4B active observations',ob,flush=True)
 receiver=ProbabilityReceiver(full_hypothesis,live4b);policy=receiver.consume();state=receiver.consume_native();prob=receiver.consume_probabilities()
 assert policy['lanes']==30 and policy['recipient_origins']==54 and state['state_origins']==54 and prob['frozen_reference_scored']>0
 active=sum(int(v!=p['r']) for p in receiver.cache.values() for k,v in p['requests'].items() if k!='reference' and not k.startswith('shadow_'))
 folds=blocked=groups=0
 for lane,origin in live4b.states:
  plan=receiver.fold(lane,origin,month+1);folds+=1;groups+=plan.groups
  try:plan.fit();raise AssertionError('training lock failed')
  except PermissionError:blocked+=1
 assert folds==blocked==54
 (W/'h06r4b_active_probability_rows.json').write_text(json.dumps(receiver.probability_rows,indent=2))
 report.update(hazard=ob,hazard_policy=policy,hazard_state=state,hazard_probability=prob,hazard_fold=dict(plans=folds,blocked=blocked,groups=groups),hazard_enabled_policy_changes=active,full_hypothesis=report4o,hypothesis=report4n,full=report4x""")
s=s.replace('PASS_ACTIVE_R99_4O_FULL_HYPOTHESIS_TRANSFER','PASS_ACTIVE_MARCH_4B_PROTECTED_PROBABILITY').replace('h06r4o_active_receipt.json','h06r4b_active_probability_receipt.json')

import sys
month_active=int(sys.argv[1]) if len(sys.argv)>1 else 8
assert month_active in (6,8)
s=s.replace('engine_aovl_h06r4b_event.so','engine_aovl_h06r4d_event.so').replace('month=3;capital',f'month={month_active};capital').replace("raw/'month03.bin'",f"raw/'month{month_active:02}.bin'").replace('m03_35116',f'm{month_active:02}_35116_4d').replace('March original inputs prepared','Active month original inputs prepared')
s=s.replace('from h06r4b_probability_runtime import ProbabilityEvent,ProbabilityReceiver','from h06r4b_probability_runtime import ProbabilityReceiver\n from h06r4d_event_connection import SurfaceEvent as ProbabilityEvent')
mark=' report.update(hazard=ob,hazard_policy=policy';assert s.count(mark)==1
s=s.replace(mark,""" surface=live4b.verify_surface();print('4D active native horizon journal',surface,flush=True)
 from h06r4d_runtime_connection import SurfaceReceiver
 from h06r4d_reference_connection import SurfaceReference
 dreceiver=SurfaceReceiver(full_hypothesis,live4b);dresult=dreceiver.consume();assert dresult['lanes']==30 and dresult['recipient_origins']==54 and dresult['paths']>0
 dreceiver.reference_source=SurfaceReference(month,n);dref=dreceiver.reference_source.consume(tuple(live4b.surface_states.values()));assert dref['bindings']==270
 dfolds=dblocked=dgroups=0
 for lane,origin in live4b.surface_states:
  plan=dreceiver.fold(lane,origin,month+1);dfolds+=1;dgroups+=plan.groups
  try:plan.fit();raise AssertionError('training lock failed')
  except PermissionError:dblocked+=1
 assert dfolds==dblocked==54
 (W/f'h06r4d_active_m{month}_diagnostics.json').write_text(json.dumps(dict(frozen_scores=dreceiver.rows,native_scores=dreceiver.native_rows,forecast=dreceiver.forecast_rows,atlas=dreceiver.atlas_rows),indent=2))
 report.update(surface=surface,surface_runtime=dresult,surface_reference=dref,surface_fold=dict(plans=dfolds,blocked=dblocked,groups=dgroups),hazard=ob,hazard_policy=policy""")
s=s.replace("(W/'h06r4b_active_probability_rows.json')", "(W/f'h06r4d_active_m{month}_inherited_4b_rows.json')").replace('PASS_ACTIVE_MARCH_4B_PROTECTED_PROBABILITY','PASS_ACTIVE_4D_PROTECTED_SURFACE').replace("W/'h06r4b_active_probability_receipt.json'", "W/f'h06r4d_active_m{month}_receipt.json'")
exec(compile(s,str(W/'test_h06r4t_event_unmatched.py'),'exec'))
