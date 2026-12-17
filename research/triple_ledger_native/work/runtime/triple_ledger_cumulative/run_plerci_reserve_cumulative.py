"""Add PLERCI28–39 original reserve-reference receiver to the previous driver."""
import pathlib
import run_plerci_cliff_episode_branch_cumulative as parent
mark="  result['plerci20_27_runtime']=branch_release.connect(n-1)"
assert parent.src.count(mark)==1
src=parent.src.replace(mark,mark+'''
  from plerci_reserve_connection import ReserveReceiver
  reserve=ReserveReceiver(new,h,q,month)
  result['plerci28_39_runtime']=reserve.connect(n-1)
''').replace('ordinary_plerci_cliff_episode_branch_cumulative_m','ordinary_plerci_reserve_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
