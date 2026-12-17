"""Attach original RANGE01 recipient to latest additive driver."""
import pathlib
import run_plerci_veto_cumulative as parent
mark="  result['plerci01_03_runtime']=plerci_initial.connect()"
assert parent.src.count(mark)==1
src=parent.src.replace(mark,mark+'''
  from range01_native_connection import Range01Receiver
  range01_receiver=Range01Receiver(plerci_seq)
  result['range01_runtime']=range01_receiver.connect()
''').replace('ordinary_plerci_veto_cumulative_m','ordinary_range01_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
