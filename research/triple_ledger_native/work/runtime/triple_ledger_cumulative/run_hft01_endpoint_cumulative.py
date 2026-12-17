"""Add bounded lane-wide HFT01 policy without modifying any parent artifact."""
import pathlib
import run_hft01_07_08_cumulative as parent
src=parent.src
old='  from hft01_07_learner_connection import HFT1Receiver,HFT7LearnerReceiver'
assert src.count(old)==1
src=src.replace(old,'  from hft01_endpoint_memory_connection import HFT1EndpointReceiver as HFT1Receiver\n  from hft01_07_learner_connection import HFT7LearnerReceiver').replace('ordinary_hft01_07_08_cumulative_m','ordinary_hft01_endpoint_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
