"""Append HFT02-06 and HFT08 to the protected cumulative native witness.
No fitting, decision authority change, or new trade execution policy.
"""
import pathlib
import run_h06r_cycles123_cumulative as parent
src=parent.src
mark="  for cycle in (1,2,3):\n   result[f'h06r_cycle{cycle}_runtime']=inherited_cycles.connect(cycle)"
assert src.count(mark)==1
src=src.replace(mark,mark+'''
  from hft02_03_connection import HFTReceiver
  from hft04_05_connection import HFT45Receiver
  from hft06_connection import HFT6Receiver
  from hft08_connection import HFT8Receiver
  inherited_hft=HFTReceiver(inherited_cycles)
  for mechanism in (2,3):
   result[f'hft{mechanism:02d}_runtime']=inherited_hft.connect(mechanism)
  inherited_hft45=HFT45Receiver(inherited_hft)
  for mechanism in (4,5):
   result[f'hft{mechanism:02d}_runtime']=inherited_hft45.connect(mechanism)
  inherited_hft6=HFT6Receiver(inherited_hft)
  result['hft06_runtime']=inherited_hft6.connect()
  inherited_hft8=HFT8Receiver(inherited_hft)
  result['hft08_runtime']=inherited_hft8.connect()
''').replace('ordinary_h06r_cycles123_cumulative_m','ordinary_hft02_08_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
