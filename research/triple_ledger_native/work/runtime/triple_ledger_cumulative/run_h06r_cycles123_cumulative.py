"""Additive cumulative entry point: preserve earlier 4K–4M recipients and append
Cycle 1, Cycle 2, Cycle 3 on the exact same settled native book frontier.
Connection-only; no model training or policy promotion.
"""
import pathlib
import run_h06r4klm_cumulative as parent
src=parent.src
mark="  structural=StructuralReceiver(paired);result['h06r4m_runtime']=structural.consume()"
assert src.count(mark)==1
src=src.replace(mark,mark+'''
  from h06r_cycles123_connection import Cycle123Receiver
  inherited_cycles=Cycle123Receiver.from_frontier(full_hypothesis_receiver,live4e.states,month)
  for cycle in (1,2,3):
   result[f'h06r_cycle{cycle}_runtime']=inherited_cycles.connect(cycle)
''').replace('ordinary_h06r4klm_cumulative_m','ordinary_h06r_cycles123_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
