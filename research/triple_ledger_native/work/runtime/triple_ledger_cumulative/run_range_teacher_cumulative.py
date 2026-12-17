"""Add RANGE01 and RANGE03–05 missing original independent teacher consumers."""
import pathlib
import run_range02_04_cumulative as parent
m1="  result['range01_runtime']=range01_receiver.connect()"
m2="  result['range03_04_runtime']=range03_04_receiver.connect()"
assert parent.src.count(m1)==parent.src.count(m2)==1
src=parent.src.replace(m1,m1+'''
  from range01_teacher_connection import Range01Learning
  range01_learning=Range01Learning(range01_receiver)
  range01_teacher_receipt=range01_learning.prepare()
  range01_teacher_cut=int(plerci_seq.q['t'][-1])+1
  range01_teacher_receipt.update(teacher_bindings=sum(range01_learning.teacher_arguments(k,range01_teacher_cut) is not None for k in range01_learning.jobs),progression_bindings=sum(range01_learning.progression_arguments(k,range01_teacher_cut,range01_receiver.cut) is not None for k in range01_learning.jobs),fit_called=False,authority_changed=False)
  result['range01_independent_teacher']=range01_teacher_receipt
''').replace(m2,m2+'''
  from range05_independent_connection import Range05Independent
  from range_directional_teacher_connection import DirectionalTeachers
  range05_independent=Range05Independent(range03_04_receiver)
  result['range05_independent']=range05_independent.prepare()
  range_directional_teachers=DirectionalTeachers(range05_independent)
  result['range_directional_teachers']=range_directional_teachers.build()
  if range05_independent.month>1:
   proposal_ref_rows=0
   proposal_ref_known=0
   for lane_key in range05_independent.lanes:
    proposal_packet=range05_independent.proposal_packet(lane_key,dict(heads=range05_independent.source.head[range05_independent.month]),diagnostic=True)
    proposal_ref_rows+=len(proposal_packet['f'])
    proposal_ref_known+=int(proposal_packet['valid'].sum())
   result['range05_proposal_reference']=dict(rows=proposal_ref_rows,known=proposal_ref_known,reference_only=True,fit_called=False)
''').replace('ordinary_range02_04_cumulative_m','ordinary_range_teacher_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None}
 exec(compile(src,e['__file__'],'exec'),e)
