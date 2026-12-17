"""Add original PLERCI sequence/continuity recipients to cumulative driver."""
import pathlib
import run_hft08_active_guard_cumulative as parent
mark="  result['hft08_active_guard_runtime']=active_guard.connect(n-1)"
assert parent.src.count(mark)==1
src=parent.src.replace(mark,mark+'''
  from plerci_sequence_connection import SequenceReceiver
  from plerci_capital_connection import ActualChain,CapitalReceiver
  seqref={tuple(p['identity']):np.asarray(p['grades']['reference']['exit']).reshape(-1) for p in full_hypothesis_receiver.cache.values() if p is not None}
  plerci_seq=SequenceReceiver(inherited_cycles,f[::2],seqref)
  result['plerci08_09_runtime']=plerci_seq.connect()
  actual_chain=ActualChain(q,f,candidate[1],month,complete_journal=True)
  plerci_capital=CapitalReceiver(plerci_seq,actual_chain)
  result['plerci10_12_runtime']=plerci_capital.connect()
''').replace('ordinary_hft08_active_guard_cumulative_m','ordinary_plerci_sequence_capital_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
