"""Add recovered source prognostic teacher and May support to prior driver."""
import pathlib
import run_plerci_reserve_cumulative as parent
old='  from plerci_reserve_connection import ReserveReceiver\n  reserve=ReserveReceiver(new,h,q,month)'
new='  from plerci_reserve_source_completion import SourceCompleteReserveReceiver\n  reserve=SourceCompleteReserveReceiver(new,h,q,month)'
assert parent.src.count(old)==1
src=parent.src.replace(old,new).replace('ordinary_plerci_reserve_cumulative_m','ordinary_plerci_reserve_source_complete_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
