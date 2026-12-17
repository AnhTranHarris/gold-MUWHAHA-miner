"""Cumulative 4H/4I connection run. Retain earlier callbacks, skip repeated qualification."""
import pathlib
import run_h06r4f_4g_corrected_frontier as parent
src=parent.src
old='from h06r4t_event_connection import R61FillConsumer,verify_downstream';assert src.count(old)==1
src=src.replace(old,'from h06r4t_event_connection import verify_downstream\n from h06r4hi_connection import ClockFillConsumer as R61FillConsumer')
a=src.index(" result['h06r4f_event']=live4f.finish()");b=src.index(" out=W/f'ordinary_h06r4g_runtime_m{month}_{n}_receipt.json'",a)
src=src[:a]+''' from h06r4hi_connection import ClockTargetReceiver
 try:
  clock_target=ClockTargetReceiver(full_hypothesis_receiver,live4t,live4e.states,month)
  result['h06r4h_runtime'],result['h06r4i_runtime']=clock_target.consume()
  assert result['h06r4h_runtime']['recipient_origins']==54 and result['h06r4i_runtime']['recipient_origins']==54
  print('4H native clock recipients',result['h06r4h_runtime'],flush=True)
  print('4I native target recipients',result['h06r4i_runtime'],flush=True)
 finally:live4t.release_clock()
'''+src[b:]
src=src.replace("out=W/f'ordinary_h06r4g_runtime_m{month}_{n}_receipt.json'","out=W/f'ordinary_h06r4hi_runtime_m{month}_{n}_receipt.json'")
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
