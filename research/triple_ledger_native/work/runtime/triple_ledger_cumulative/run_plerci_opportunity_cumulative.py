"""Add original opportunity, daily-chain and capital sequence teachers.
The new receivers observe only; protected execution and original fitting remain disabled.
"""
import pathlib
import run_plerci_longitudinal_cumulative as parent
mark="  result['plerci_longitudinal_runtime']['capital_consumer']=attach_capital_feedback(longitudinal,plerci_capital)"
assert parent.src.count(mark)==1
src=parent.src.replace(mark,mark+'''
  from plerci_opportunity_teacher_connection import MatureOpportunity,AffordableTeacher,native_book_records,source_bindings
  from plerci_source_capital_sequence_teachers import original_capital_sequence_bindings
  from plerci_daily_teacher_reference import saved_daily_source_arguments
  loss_book=np.empty_like(book);assert B(new,'ml_read',[P,P,I])(h,ptr(loss_book),len(book))
  opportunity_records=native_book_records(q,f,z['s'][:len(f)],candidate[1],book,loss_book)
  opportunity_population=MatureOpportunity(q,f,z['s'][:len(f)],candidate[1],opportunity_records,complete_journal=True)
  opportunity_cut=int(q['t'][-1])+1
  result['plerci03_opportunity_teacher_runtime']=opportunity_population.attach(plerci_initial,opportunity_cut)
  affordable_teacher=AffordableTeacher(opportunity_population,plerci_capital.lanes,month)
  result['plerci11_affordable_teacher_runtime']=affordable_teacher.connect(opportunity_cut)
  plerci_capital.affordable_teacher=affordable_teacher
  plerci_capital.opportunity_teacher_arguments=affordable_teacher.opportunity
  plerci_capital.wait_teacher_arguments=affordable_teacher.wait
  plerci_capital.original_opportunity_teacher_arguments=source_bindings
  plerci_capital.original_capital_sequence_teacher_arguments=original_capital_sequence_bindings
  plerci_seq.original_source_teacher_arguments=original_capital_sequence_bindings
  plerci_capital.original_daily_source_arguments=saved_daily_source_arguments
''').replace('ordinary_plerci_longitudinal_cumulative_m','ordinary_plerci_opportunity_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None,'prior_book_feedback':()}
 exec(compile(src,e['__file__'],'exec'),e)
