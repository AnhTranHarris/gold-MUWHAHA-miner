"""Bounded protected lifecycle with all H06R consumers through 4E."""
from pathlib import Path
import ast,sys
W=Path(__file__).resolve().parent;p=W/'test_h06r4d_active_runtime.py'
tree=ast.parse(p.read_text());last=tree.body.pop();assert last.value.func.id=='exec'
# Original fixture logic, with February added as an allowed test month.
src=ast.unparse(tree).replace('in (6, 8)','in (2, 6, 8)')
if len(sys.argv)==1:sys.argv.append('2')
env={'__file__':str(p)};exec(compile(src,str(p),'exec'),env);s=env['s']
s=s.replace('engine_aovl_h06r4d_event.so','engine_aovl_h06r4e_event.so')
mark=' live4b=ProbabilityEvent(new,h,quote_tape,month,n,states=tuple(untrained_states(month)))';assert s.count(mark)==1
s=s.replace(mark,mark+'\n from h06r4e_runtime_connection import CompleteAtlasEvent,AtlasReceiver\n live4e=CompleteAtlasEvent(new,h,month,n)')
mark=' report.update(surface=surface,surface_runtime=dresult';assert s.count(mark)==1
s=s.replace(mark,""" origins={(int(t),int(side),int(f)) for (t,side),f in live4e.trades.items()}
 origins.update((int(k[0]),int(k[2]),int(p['fill'])) for k,p in full_hypothesis.cache.items() if p is not None)
 atlas_event=live4e.finish(sorted(origins));print('4E native journal',atlas_event,flush=True)
 ereceiver=AtlasReceiver(full_hypothesis,live4e);atlas_runtime=ereceiver.consume();print('4E matured recipients',atlas_runtime,flush=True)
 assert atlas_runtime['lanes']==30 and atlas_runtime['recipient_origins']==54 and atlas_runtime['forecast_event_grade_links']>0
 atlas_reference=ereceiver.reference.consume(live4e.states);assert atlas_reference['bindings']==270
 folds=blocked=0
 for lane,origin in live4e.states:
  plan=ereceiver.fold(lane,origin,month+1);folds+=1
  try:plan.fit();raise AssertionError('training lock failed')
  except PermissionError:blocked+=1
 assert folds==blocked==54
 report.update(atlas_event=atlas_event,atlas_runtime=atlas_runtime,atlas_reference=atlas_reference,atlas_fold=dict(plans=folds,blocked=blocked),surface=surface,surface_runtime=dresult""")
s=s.replace('h06r4d_active_m{month}_','h06r4e_active_m{month}_').replace('PASS_ACTIVE_4D_PROTECTED_SURFACE','PASS_PROTECTED_4E_ATLAS')
exec(compile(s,str(W/'test_h06r4e_protected_runtime.py'),'exec'))
