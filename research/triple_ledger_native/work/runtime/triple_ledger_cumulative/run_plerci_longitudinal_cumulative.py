"""Add independent PLERCI sequence memory and earlier native branch references."""
import pathlib
import run_ln01_r1_ln4345_cumulative as parent
mark="  result['plerci10_12_runtime']=plerci_capital.connect()"
mark2="  result['plerci28_39_runtime']=reserve.connect(n-1)"
assert parent.src.count(mark)==1 and parent.src.count(mark2)==1
src=parent.src.replace(mark,mark+'''
  from plerci_longitudinal_feedback import BookFeedback,attach_capital_feedback,NativeBranchSupport
  longitudinal=BookFeedback(inherited_cycles,globals().get('prior_book_feedback',()))
  result['plerci_longitudinal_runtime']=longitudinal.connect()
  result['plerci_longitudinal_runtime']['capital_consumer']=attach_capital_feedback(longitudinal,plerci_capital)
''').replace(mark2,mark2+'''
  reserve.native_branch_support=NativeBranchSupport.saved(month,int(q['t'][0]))
  result['plerci_native_branch_support_runtime']=reserve.native_branch_support.attach(reserve)
''').replace('ordinary_ln01_r1_ln4345_cumulative_m','ordinary_plerci_longitudinal_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None,'prior_book_feedback':()}
 exec(compile(src,e['__file__'],'exec'),e)
