"""Add original HFT01/HFT07 deferred learners to the inherited HFT08 parent-reference driver.
No fitting or authority activation."""
import pathlib
import run_hft08_parent_memory_cumulative as parent
src=parent.src
mark="  result['hft08_parent_memory_runtime']=inherited_hft8_parent.connect()"
assert src.count(mark)==1
src=src.replace(mark,mark+'''
  from hft01_07_learner_connection import HFT1Receiver,HFT7LearnerReceiver
  inherited_hft1=HFT1Receiver(inherited_hft)
  result['hft01_learner_runtime']=inherited_hft1.connect()
  inherited_hft7=HFT7LearnerReceiver(inherited_hft)
  result['hft07_learner_runtime']=inherited_hft7.connect()
''').replace('ordinary_hft08_parent_memory_cumulative_m','ordinary_hft01_07_08_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
