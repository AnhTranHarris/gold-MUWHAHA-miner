"""Add LN17–25 recipient mechanism to the existing cumulative driver."""
import pathlib
import run_range_teacher_cumulative as parent
marker="  result['range_directional_teachers']=range_directional_teachers.build()"
assert parent.src.count(marker)==1
src=parent.src.replace(marker,marker+'''
  from ln17_25_connection import LN1725Receiver
  ln17_25_receiver=LN1725Receiver(inherited_cycles)
  result['ln17_25_runtime']=ln17_25_receiver.connect()
''').replace('ordinary_range_teacher_cumulative_m','ordinary_ln17_25_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
