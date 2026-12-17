"""Attach RANGE02, RANGE03 and RANGE04 after RANGE01, without reworking the parent."""
import pathlib
import run_range01_cumulative as parent
mark="  result['range01_runtime']=range01_receiver.connect()"
assert parent.src.count(mark)==1
src=parent.src.replace(mark,mark+'''
  from range02_connection import Range02Receiver
  range02_receiver=Range02Receiver(plerci_seq)
  result['range02_runtime']=range02_receiver.connect()
  from range03_04_connection import Range0304Receiver
  range03_04_receiver=Range0304Receiver(plerci_seq)
  result['range03_04_runtime']=range03_04_receiver.connect()
''').replace('ordinary_range01_cumulative_m','ordinary_range02_04_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
