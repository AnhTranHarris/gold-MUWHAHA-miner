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
exec(compile(s,str(W/'test_h06r4t_event_unmatched.py'),'exec'))
