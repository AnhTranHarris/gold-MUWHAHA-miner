"""Additive 4F source/runtime driver, inherits every 4E hook and consumer."""
import sys
import run_ordinary_h06r4e_runtime as parent
src=parent.src.replace('engine_aovl_h06r4e_event.so','engine_aovl_h06r4f_optimized.so')
mark=' live4e=CompleteAtlasEvent(new,h,month,n,prior_atlas_states)';assert src.count(mark)==1
src=src.replace(mark,mark+'''
 from h06r4f_sequence_connection import SequenceEvent,SequenceReceiver,SequenceSource
 live4f=SequenceEvent(new,h,live4e.q,month,n)''')
mark=" out=W/f'ordinary_h06r4e_runtime_m{month}_{n}_receipt.json'";assert src.count(mark)==1
src=src.replace(mark,""" result['h06r4f_event']=live4f.finish()
 receiver4f=SequenceReceiver(full_hypothesis_receiver,live4f,live4e.states,SequenceSource(full_hypothesis_receiver.source.source))
 result['h06r4f_runtime']=receiver4f.consume()
 assert result['h06r4f_runtime']['recipient_origins']==54
 out=W/f'ordinary_h06r4f_runtime_m{month}_{n}_receipt.json'""")
compile(src,__file__,'exec')
def run(month=2,quotes=30000,states=None):
 argv=sys.argv[:];sys.argv=[str(parent.parent.parent.parent.parent.parent.parent.path),str(month),str(quotes)]
 e={'__file__':sys.argv[0],'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':states}
 try:exec(compile(src,e['__file__'],'exec'),e)
 finally:sys.argv=argv
 return e['result'],e['receiver4f']
if __name__=='__main__':run(*(map(int,sys.argv[1:]) if len(sys.argv)>1 else (2,30000)))
