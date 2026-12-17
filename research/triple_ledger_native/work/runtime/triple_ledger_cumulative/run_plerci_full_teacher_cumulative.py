"""Cumulative pretraining attachment of original full daily and isolated
account episode/action/release teacher contracts. Source references only.
No fitting, new policy authority, or mutation of protected execution.
"""
import pathlib
import run_plerci_opportunity_cumulative as parent
mark="  plerci_capital.original_daily_source_arguments=saved_daily_source_arguments"
assert parent.src.count(mark)==1
src=parent.src.replace(mark,'''  from plerci_month_daily_teacher_connection import complete_source_daily_arguments
  from plerci_episode_branch_native_teachers import native_episode_arguments,native_action_arguments,native_release_arguments
  from plerci01_03_connection import source_arguments as initial_source_arguments
  from plerci_recovery_connection import historical_arguments as recovery_source_arguments
  plerci_capital.original_daily_source_arguments=complete_source_daily_arguments
  plerci_initial.original_source_teacher_arguments=initial_source_arguments
  plerci_initial.original_recovery_source_arguments=recovery_source_arguments
  episode.native_reference_teacher_arguments=native_episode_arguments
  branch_release.native_action_reference_teacher_arguments=native_action_arguments
  branch_release.native_release_reference_teacher_arguments=native_release_arguments
  result['plerci_full_teacher_interfaces']={'daily_source_forward_months':list(range(3,10)),'isolated_episode_domains':['predicted','buy-only','sell-only'],'branch_domain':'predicted','reserve_scenarios':['natural','stress'],'fit_called':False,'authority_changed':False,'independent_account_population_claim':False}
''').replace('ordinary_plerci_opportunity_cumulative_m','ordinary_plerci_full_teacher_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None,'prior_book_feedback':()}
 exec(compile(src,e['__file__'],'exec'),e)
