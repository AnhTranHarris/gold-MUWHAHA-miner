"""Attach original LN43–45 teacher contracts to LN01/R1 successor; no fitting."""
import pathlib
import run_ln01_r1_cumulative as parent
marker="  result['ln01_r1_runtime']=ln01_r1_receiver.connect()"
assert parent.src.count(marker)==1
src=parent.src.replace(marker,marker+'''
  from ln43_44_teacher_connection import LN4344TeacherReceiver
  from ln45_fold_connection import LN45FoldReceiver
  ln43_44_teacher_receiver=LN4344TeacherReceiver(inherited_cycles)
  result['ln43_44_teacher_runtime']=ln43_44_teacher_receiver.connect()
  ln45_fold_receiver=LN45FoldReceiver(ln43_44_teacher_receiver)
  result['ln45_fold_runtime']=ln45_fold_receiver.connect()
''').replace('ordinary_ln01_r1_cumulative_m','ordinary_ln01_r1_ln4345_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
