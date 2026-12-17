"""Full additive pretraining entry point retaining 4F/4G and 4H/4I consumers.
The focused 4KLM witness is a separate bounded driver. No training calls.
"""
import pathlib
import run_h06r4f_4g_corrected_frontier as parent
src=parent.src
old='from h06r4t_event_connection import R61FillConsumer,verify_downstream';assert src.count(old)==1
src=src.replace(old,'from h06r4t_event_connection import verify_downstream\n from h06r4hi_connection import ClockFillConsumer as R61FillConsumer')
mark=" out=W/f'ordinary_h06r4g_runtime_m{month}_{n}_receipt.json'";assert src.count(mark)==1
src=src.replace(mark,''' from h06r4hi_connection import ClockTargetReceiver
 from h06r4k_connection import PairedReceiver
 from h06r4lm_connection import AdverseReceiver,StructuralReceiver
 # Retain all prior recipient consumers and append the new three mechanisms.
 try:
  clock_target=ClockTargetReceiver(full_hypothesis_receiver,live4t,live4e.states,month)
  result['h06r4h_runtime'],result['h06r4i_runtime']=clock_target.consume()
  paired=PairedReceiver(full_hypothesis_receiver,live4t,live4e.states,month,live4b)
  result['h06r4k_runtime']=paired.consume()
  adverse=AdverseReceiver(paired);result['h06r4l_runtime']=adverse.consume()
  structural=StructuralReceiver(paired);result['h06r4m_runtime']=structural.consume()
 finally:live4t.release_clock()
 out=W/f'ordinary_h06r4klm_cumulative_m{month}_{n}_receipt.json' ''')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
