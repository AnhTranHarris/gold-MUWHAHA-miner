"""Append actual guard receiver to the existing cumulative source; no authority."""
import pathlib
import run_hft09_endpoint_cumulative as parent
src=parent.src.replace('engine_aovl_h06r4f_optimized.so','engine_aovl_hft08_active_guard.so')
mark="  result['hft09_learner_runtime']=inherited_hft9.connect()"
assert src.count(mark)==1
src=src.replace(mark,mark+'''
  from hft08_active_guard_connection import ActiveGuardReceiver
  active_guard=ActiveGuardReceiver(new,h,q,np.memmap(source_tape,QT,'r'),month,candidate[1])
  result['hft08_active_guard_runtime']=active_guard.connect(n-1)
''').replace('ordinary_hft09_endpoint_cumulative_m','ordinary_hft08_active_guard_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
