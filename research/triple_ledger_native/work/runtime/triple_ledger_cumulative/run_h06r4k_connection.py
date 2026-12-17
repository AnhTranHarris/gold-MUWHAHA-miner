"""4K ordinary native recipient connection, preserving predecessor callbacks."""
import pathlib
import run_h06r4hi_focused_frontier as parent
src=parent.src
a=src.index(' from h06r4hi_connection import ClockTargetReceiver');b=src.index(' out=W/',a)
src=src[:a]+''' from h06r4k_connection import PairedReceiver
 try:
  paired=PairedReceiver(full_hypothesis_receiver,live4t,live4e.states,month,live4b)
  result['h06r4k_runtime']=paired.consume()
  assert result['h06r4k_runtime']['recipient_origins']==54 and result['h06r4k_runtime']['events']>0
  print('4K native paired recipients',result['h06r4k_runtime'],flush=True)
 finally:live4t.release_clock()
'''+src[b:]
src=src.replace('ordinary_h06r4hi_focused_m','ordinary_h06r4k_runtime_m').replace('PASS_FOCUSED_NATIVE_CLOCK_TARGET_CONNECTION','PASS_FOCUSED_NATIVE_PAIRED_CONNECTION')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
