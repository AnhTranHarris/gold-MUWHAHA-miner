"""Add LN01 and recovered R1 receiver; no fitting or authority change."""
import pathlib
import run_ln34_45_cumulative as parent
marker="  result['ln34_45_policy_runtime']=ln34_45_policy_receiver.connect()"
assert parent.src.count(marker)==1
src=parent.src.replace(marker,marker+'''
  from ln01_r1_connection import LN01R1Receiver
  ln01_r1_receiver=LN01R1Receiver(inherited_cycles)
  result['ln01_r1_runtime']=ln01_r1_receiver.connect()
''').replace('ordinary_ln34_45_cumulative_m','ordinary_ln01_r1_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
