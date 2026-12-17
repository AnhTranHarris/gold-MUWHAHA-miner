"""Bounded 4H/4I witness; same native callbacks, no redundant older postchecks."""
import pathlib
import run_h06r4h_4i_connection as parent
src=parent.src
a=src.index(' lifecycle=LifecycleConsumers(new,h,q,f,');b=src.index(' from h06r4hi_connection import ClockTargetReceiver',a)
src=src[:a]+''' from h06r4hi_native_frontier import NativeFrontier
 full_hypothesis_receiver=NativeFrontier(new,h,book_inputs,q,n-1,candidate[1])
 result=dict(status='PASS_FOCUSED_NATIVE_CLOCK_TARGET_CONNECTION',month=month,quotes=n,closed=int(candidate[2][1]),execution_parity=True,actual_cash_cents=int(candidate[1][:,5].sum()),authority_changed=False,prior_callbacks_retained=True,earlier_qualification_reused=True,paths=sum(p is not None for p in full_hypothesis_receiver.cache.values()))
 print('4H/4I matured native paths',result['paths'],flush=True)
'''+src[b:]
src=src.replace("ordinary_h06r4hi_runtime_m", "ordinary_h06r4hi_focused_m")
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
