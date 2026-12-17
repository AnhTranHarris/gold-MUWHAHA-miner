"""Append original HFT09 learners and bounded HFT01 memory to cumulative source.
All execution authority and new fitting remain disabled."""
import pathlib
import run_hft01_endpoint_cumulative as parent
src=parent.src
mark="  result['hft07_learner_runtime']=inherited_hft7.connect()"
assert src.count(mark)==1
src=src.replace(mark,mark+'''
  from hft09_learner_connection import HFT9Receiver
  inherited_hft9=HFT9Receiver(inherited_hft8_parent)
  result['hft09_learner_runtime']=inherited_hft9.connect()
''').replace('ordinary_hft01_endpoint_cumulative_m','ordinary_hft09_endpoint_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
