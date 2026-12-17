"""Attach corrected R99 state reader, native fold plan and real five-variant
consumer to the cumulative assembly. Existing parent remains immutable."""
import pathlib
import run_r99_corrected_cumulative as parent
src=parent.src.replace('from r99_reciprocal_runtime import ConnectedR99V16\nv16=ConnectedR99V16()','from r99_operational_port import OperationalR99V16\nv16=OperationalR99V16()')
mark=" from r99_live_book_port import NativeR99Port\n v16.r99_port=NativeR99Port(new,h,q,month,f,z['s'][:len(f)])"
assert src.count(mark)==1
src=src.replace(mark,""" from r99_operational_port import OperationalR99Port
 from r99_chronological_assembly import CarryStore,ChronologicalR99,NativeCalibration,ForwardR99
 r99_store=CarryStore(os.environ.get('TL_R99_CARRY_DIRECTORY',str(source_tape.parent/'r99_native_carries')),source_tape.parent)
 v16.r99_port=OperationalR99Port(new,h,q,month,f,z['s'][:len(f)],carry_store=r99_store)""")
mark="  if r99_native.complete_native_month and os.environ.get('TL_R99_CARRY_DIRECTORY'):\n   result['r99_carry']=save_r99_carry(r99_native,pathlib.Path(os.environ['TL_R99_CARRY_DIRECTORY'])/f'r99_m{month:02}.npz',source_tape)"
assert src.count(mark)==1
src=src.replace(mark,"""  r99_chronology=ChronologicalR99(r99_native,r99_store)
  r99_calibration=NativeCalibration(r99_native)
  r99_forward=ForwardR99(r99_chronology)
  result['r99_chronology']=r99_chronology.receipt()
  if r99_native.complete_native_month:
   result['r99_carry']=r99_store.commit(r99_native,source_tape,frontier=n-1,offer_count=v16.r99_port.calls,record_count=len(opportunity_records),execution_finished=True,execution_parity=True)
  # Earlier native populations remain required even if the current month is complete.
  # Materialize only one lane's original fit arguments at a time; no fitting.
  if r99_native.complete_native_month and all(r99_store.availability(month).values()) and month>1:
   result['r99_chronology']['bound_prior_lane_jobs']=sum(len(j) for _,_,j in r99_chronology.plans())
""").replace('ordinary_r99_corrected_cumulative_m','ordinary_r99_chronological_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None,'prior_book_feedback':()}
 exec(compile(src,e['__file__'],'exec'),e)
