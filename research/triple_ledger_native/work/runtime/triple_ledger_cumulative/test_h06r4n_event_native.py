from pathlib import Path
import ast
W=Path(__file__).resolve().parent
p=W/'test_h06r4x_event_full_native.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec';env={'__file__':str(p)};exec(compile(tree,str(p),'exec'),env);s=env['s']
s=s.replace('engine_aovl_h06r4w_event.so','engine_aovl_h06r4n_event.so')
mark=" live4u=CompleteMemoryConsumer(new,h,raw/'month02.bin',month,n,live4t,live4r.source.race.trace)";assert s.count(mark)==1
s=s.replace(mark,mark+'''
 from h06r4n_event_connection import HypothesisEvent,HypothesisState,StateIdentity,MODES,ROLES,lane_teacher,LANES
 from types import MappingProxyType
 states=[HypothesisState(StateIdentity(key,origin,lane_teacher(key,origin),month,month-1,1),MappingProxyType({}),MappingProxyType({m:MappingProxyType({}) for m in MODES}),MappingProxyType({m+'_'+r:None for m in MODES for r in ROLES})) for key in LANES for origin in ('own','peer') if origin=='own' or key[2]>=0]
 live4n=HypothesisEvent(new,h,raw/'month02.bin',month,n,states)
''')
mark=' fs,fr,report4x=connect_h06r4x_event(mr,o,verify_source=True)';assert s.count(mark)==1
s=s.replace(mark,mark+'''
 nr=live4n.connect(fr);blocked=0;folds=0;source_links=0;source_rows=0;teacher_jobs=0;economic_jobs=0
 for key in nr.histories:
  for origin in ('own','peer'):
   if origin=='peer' and key[2]<0:continue
   fold=nr.fold(key,origin,month+1);folds+=1;teacher_jobs+=len(fold.teacher_jobs);economic_jobs+=len(fold.economic_jobs)
   for source_origin in ('source','R99 broad','R64 balanced','R61 broad','R120 volume broad'):
    if source_origin not in ('source','R99 broad','R64 balanced','R61 broad','R120 volume broad'):continue
    ref=nr.reference_inputs(key,source_origin,n-1,origin=='peer');assert ref['reference_only'];z0=ref['inputs'];assert (z0['s']==lane_teacher(key,origin)[1]).all() and (z0['ready']<n-1).all();source_links+=1;source_rows+=len(z0['f'])
   try:fold.fit();raise AssertionError('training lock failed')
   except PermissionError:blocked+=1
 report4n=nr.receipt();report4n.update(fold_bindings=folds,blocked_fits=blocked,states=len(states),source_recipient_links=source_links,source_recipient_paths=source_rows,native_teacher_argument_groups=teacher_jobs,native_economic_argument_groups=economic_jobs)
 (W/'h06r4n_native_policy_scores.json').write_text(json.dumps(dict(reference=nr.score_rows(),native=nr.native_score_rows()),indent=2))
 assert report4n['lanes']==30 and report4n['recipient_origins']==54 and report4n['landmark_clocks']==10 and folds==blocked==54
 assert report4n['native_state_matured_paths']>0 and report4n['native_state_reads']>0
''')
s=s.replace("status='PASS_4X_NATIVE_EVENT_ECONOMIC_GRADER'","status='PASS_4N_NATIVE_HYPOTHESIS_EVENT'").replace('full=report4x','full=report4x,hypothesis=report4n').replace('h06r4x_event_full_native_receipt.json','h06r4n_event_native_receipt.json')
exec(compile(s,str(W/'test_h06r4r_native.py'),'exec'))
