"""Add original LN34–45 lifecycle and bounded policy recipients without fitting."""
import pathlib
import run_ln26_33_cumulative as parent
marker="  result['ln30_33_runtime']=ln30_33_receiver.connect()"
assert parent.src.count(marker)==1
src=parent.src.replace(marker,marker+'''
  from ln34_45_connection import LN3445Receiver
  from ln34_45_policy_connection import LN3445PolicyReceiver
  ln34_45_receiver=LN3445Receiver(inherited_cycles,ln30_33_receiver)
  result['ln34_45_runtime']=ln34_45_receiver.connect()
  ln34_45_policy_receiver=LN3445PolicyReceiver(ln34_45_receiver)
  result['ln34_45_policy_runtime']=ln34_45_policy_receiver.connect()
''').replace('ordinary_ln26_33_cumulative_m','ordinary_ln34_45_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
