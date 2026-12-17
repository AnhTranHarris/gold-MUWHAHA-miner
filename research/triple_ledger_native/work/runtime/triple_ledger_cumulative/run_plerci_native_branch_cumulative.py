"""Expose isolated matched-account teacher producer on the reserve receiver.
Never execute a branch on the active account and never fit during assembly.
"""
import pathlib
import run_plerci_recovery_cumulative as parent
mark='  reserve=SourceCompleteReserveReceiver(new,h,q,month)'
assert parent.src.count(mark)==1
src=parent.src.replace(mark,mark+'''
  from plerci_native_branch_teacher import NativeAccountBranches
  from functools import partial
  reserve.isolated_reference_factory=partial(NativeAccountBranches,month,q,z,e)
''').replace('ordinary_plerci_recovery_cumulative_m','ordinary_plerci_native_branch_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
