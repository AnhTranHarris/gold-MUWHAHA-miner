"""Add LN26–33 reference and independent teacher receivers; no fitting."""
import pathlib
import run_ln17_25_cumulative as parent
marker="  result['ln17_25_runtime']=ln17_25_receiver.connect()"
assert parent.src.count(marker)==1
src=parent.src.replace(marker,marker+'''
  from ln26_29_connection import LN2629Receiver
  from ln26_33_teacher_connection import TeacherReceiver,LaterReceiver
  ln26_29_receiver=LN2629Receiver(inherited_cycles)
  result['ln26_29_runtime']=ln26_29_receiver.connect()
  ln26_29_teacher=TeacherReceiver(inherited_cycles,ln26_29_receiver.teacher_streams,ln26_29_receiver.lanes)
  result['ln26_29_teacher']=ln26_29_teacher.connect()
  ln30_33_receiver=LaterReceiver(ln26_29_receiver)
  result['ln30_33_runtime']=ln30_33_receiver.connect()
''').replace('ordinary_ln17_25_cumulative_m','ordinary_ln26_33_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
