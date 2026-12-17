"""Add PLERCI13–27 reference/teacher receivers to the unchanged cumulative driver."""
import pathlib
import run_plerci_sequence_capital_cumulative as parent
mark="  result['plerci10_12_runtime']=plerci_capital.connect()"
assert parent.src.count(mark)==1
src=parent.src.replace(mark,mark+'''
  from plerci_cliff_connection import CliffReceiver
  from plerci_episode_connection import EpisodeReceiver
  from plerci_branch_release_connection import BranchReleaseReceiver
  cliff=CliffReceiver(new,h,q,f,z['s'][:len(f)],candidate[1],month,latency=0,leverage=500.,schedule_side=z['chosen'])
  result['plerci13_15_runtime']=cliff.connect(n-1)
  episode=EpisodeReceiver(q,f,month)
  result['plerci16_19_runtime']=episode.connect(n-1)
  branch_release=BranchReleaseReceiver(new,h,q,month)
  result['plerci20_27_runtime']=branch_release.connect(n-1)
''').replace('engine_aovl_hft08_active_guard.so','engine_aovl_plerci_cliff_observer.so').replace('ordinary_plerci_sequence_capital_cumulative_m','ordinary_plerci_cliff_episode_branch_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
