"""Extend existing driver with genuine original frozen parent-reference handoff.
Training and decision authority remain disabled."""
import pathlib
import run_hft02_08_cumulative as parent
src=parent.src
mark="  result['hft08_runtime']=inherited_hft8.connect()"
assert src.count(mark)==1
src=src.replace(mark,mark+'''
  from hft08_parent_memory_connection import HFT8ParentMemoryReceiver
  inherited_hft8_parent=HFT8ParentMemoryReceiver(inherited_hft8)
  result['hft08_parent_memory_runtime']=inherited_hft8_parent.connect()
''').replace('ordinary_hft02_08_cumulative_m','ordinary_hft08_parent_memory_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
