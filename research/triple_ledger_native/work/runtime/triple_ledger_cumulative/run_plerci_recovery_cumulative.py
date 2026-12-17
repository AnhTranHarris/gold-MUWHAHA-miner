"""Attach the original recovery receiver and callable isolated policy references."""
import pathlib
import run_plerci_reserve_source_complete_cumulative as parent
mark="  result['plerci08_09_runtime']=plerci_seq.connect()"
assert parent.src.count(mark)==1
src=parent.src.replace(mark,mark+'''
  from plerci_recovery_connection import RecoveryReceiver,historical_arguments
  from plerci_recovery_policy_reference import RecoveryPolicyReference
  recovery=RecoveryReceiver(plerci_seq)
  recovery.source_teacher_arguments=historical_arguments
  result['plerci04_07_runtime']=recovery.connect()
  recovery.policy_reference=None
  if month>=2:
   recovery.policy_reference=RecoveryPolicyReference(q,z,e,month)
   result['plerci04_07_runtime']['original_policy_interfaces']=list(recovery.policy_reference.interfaces())
''').replace('ordinary_plerci_reserve_source_complete_cumulative_m','ordinary_plerci_recovery_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
