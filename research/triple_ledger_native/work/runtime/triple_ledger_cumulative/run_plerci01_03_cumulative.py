"""Continue from matched-account reference successor, with initial PLERCI receiver."""
import pathlib
import run_plerci_native_branch_cumulative as parent
mark="  result['plerci08_09_runtime']=plerci_seq.connect()"
assert parent.src.count(mark)==1
src=parent.src.replace(mark,mark+'''
  from plerci01_03_connection import InitialReceiver,source_arguments
  plerci_initial=InitialReceiver(plerci_seq)
  plerci_initial.source_teacher_arguments=source_arguments
  result['plerci01_03_runtime']=plerci_initial.connect()
''').replace('ordinary_plerci_native_branch_cumulative_m','ordinary_plerci01_03_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
