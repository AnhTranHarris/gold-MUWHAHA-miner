"""Cumulative 4G entry point: same native engine, one additive event consumer."""
import sys
import run_ordinary_h06r4f_runtime as parent
src=parent.src
old='from h06r4d_event_connection import SurfaceEvent as NativePolicyEvent';assert src.count(old)==1
src=src.replace(old,'from h06r4g_incremental_connection import IncrementalEvent as NativePolicyEvent')
mark=" out=W/f'ordinary_h06r4f_runtime_m{month}_{n}_receipt.json'";assert src.count(mark)==1
src=src.replace(mark,""" from h06r4g_incremental_connection import IncrementalReceiver,IncrementalSource
 receiver4g=IncrementalReceiver(full_hypothesis_receiver,live4b,live4e.states,IncrementalSource(full_hypothesis_receiver.source.source))
 result['h06r4g_runtime']=receiver4g.consume()
 assert result['h06r4g_runtime']['recipient_origins']==54
 print('4G native incremental recipients',result['h06r4g_runtime'],flush=True)
 out=W/f'ordinary_h06r4g_runtime_m{month}_{n}_receipt.json'""")
compile(src,__file__,'exec')
def run(month=2,quotes=30000,states=None):
 argv=sys.argv[:];sys.argv=[str(parent.parent.parent.parent.parent.parent.parent.parent.path),str(month),str(quotes)]
 e={'__file__':sys.argv[0],'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':states}
 try:exec(compile(src,e['__file__'],'exec'),e)
 finally:sys.argv=argv
 return e['result'],e['receiver4g']
if __name__=='__main__':run(*(map(int,sys.argv[1:]) if len(sys.argv)>1 else (2,30000)))
