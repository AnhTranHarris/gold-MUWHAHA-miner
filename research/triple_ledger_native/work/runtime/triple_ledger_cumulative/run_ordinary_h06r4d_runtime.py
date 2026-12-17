"""Full ordinary cumulative driver: add 4D, keep every inherited consumer."""
import sys,json
import run_ordinary_h06r4b_probability as parent
src=parent.src.replace('engine_aovl_h06r4b_event.so','engine_aovl_h06r4d_event.so').replace('from h06r4b_probability_runtime import ProbabilityEvent as NativePolicyEvent,ProbabilityReceiver as NativeReceiver','from h06r4b_probability_runtime import ProbabilityReceiver as NativeReceiver\n from h06r4d_event_connection import SurfaceEvent as NativePolicyEvent')
src=src.replace('live4b=NativePolicyEvent(new,h,source_tape,month,n,states=tuple(untrained_states(month)))','live4b=NativePolicyEvent(new,h,source_tape,month,n,states=tuple(untrained_states(month)),surface_states=prior_surface_states)')
mark=" out=W/f'ordinary_h06r4b_probability_m{month}_{n}_receipt.json'";assert src.count(mark)==1
src=src.replace(mark,""" print('4D surface journal verification',flush=True)
 result['h06r4d_surface']=live4b.verify_surface();print('4D journal passed',result['h06r4d_surface'],flush=True)
 from h06r4d_runtime_connection import SurfaceReceiver
 receiver4d=SurfaceReceiver(full_hypothesis_receiver,live4b);print('4D native paths captured',len(receiver4d.cache),flush=True)
 result['h06r4d_runtime']=receiver4d.consume();print('4D mature recipients passed',result['h06r4d_runtime'],flush=True)
 assert result['h06r4d_runtime']['lanes']==30 and result['h06r4d_runtime']['recipient_origins']==54
 if month<9:
  groups=blocked=plans=populated=targets=0
  for lane,origin in live4b.surface_states:
   fold=receiver4d.fold(lane,origin,month+1);groups+=fold.groups;plans+=1;populated+=fold.nonempty_groups;targets+=fold.target_rows
   try:fold.fit();raise AssertionError('training lock failed')
   except PermissionError:blocked+=1
  result['h06r4d_fold']=dict(plans=plans,argument_groups=groups,nonempty_argument_groups=populated,target_rows=targets,blocked=blocked)
  assert plans==blocked==54
 (W/f'h06r4d_runtime_m{month}_{n}_diagnostics.json').write_text(json.dumps(dict(frozen_scores=receiver4d.rows,native_scores=receiver4d.native_rows,forecast=receiver4d.forecast_rows,atlas=receiver4d.atlas_rows),indent=2))
 from h06r4d_reference_connection import SurfaceReference
 receiver4d.reference_source=SurfaceReference(month,n)
 result['h06r4d_reference']=receiver4d.reference_source.consume(tuple(live4b.surface_states.values()));assert result['h06r4d_reference']['bindings']==270
 print('4D source recipient bindings passed',result['h06r4d_reference'],flush=True)
 out=W/f'ordinary_h06r4d_runtime_m{month}_{n}_receipt.json'""")
src=src.replace('h06r4b_probability_m{month}_{n}_rows.json','h06r4d_runtime_inherited_4b_m{month}_{n}_rows.json').replace('h06r4b_probability_m{month}_{n}_scores.json','h06r4d_runtime_inherited_4b_m{month}_{n}_scores.json')
def run(month=2,quotes=30000,states=None):
 argv=sys.argv[:];sys.argv=[str(parent.parent.parent.parent.parent.path),str(month),str(quotes)]
 e={'__file__':sys.argv[0],'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':states}
 try:exec(compile(src,e['__file__'],'exec'),e)
 finally:sys.argv=argv
 return e['result'],e['receiver4d']
if __name__=='__main__':run(*(map(int,sys.argv[1:]) if len(sys.argv)>1 else (2,30000)))
