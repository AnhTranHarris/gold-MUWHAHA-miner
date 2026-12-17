"""Add the complete new R99 book-specific counter, independent learner and
reciprocal consumer interfaces to the existing cumulative pretraining driver.
Training and order authority remain disabled. No inherited file is changed.
"""
import pathlib
import run_plerci_full_teacher_cumulative as parent
src=parent.src
mark='v16=StreamingV16()';assert src.count(mark)==1
src=src.replace(mark,'from r99_reciprocal_runtime import ConnectedR99V16\nv16=ConnectedR99V16()')
mark='  opportunity_records=native_book_records(q,f,z[\'s\'][:len(f)],candidate[1],book,loss_book)';assert src.count(mark)==1
# Keep the same native book extraction and protected lifecycle.
src=src.replace(mark,mark+'''
  result['r99_corrected_connection']=v16.connect_native_books(q,month,opportunity_records,int(q['t'][-1]))
  r99_native=v16.r99_connection
  r99_reciprocal=v16.r99_reciprocal
  from r99_original_source_history import OriginalHistory
  r99_original_history=OriginalHistory(source_tape.parent,r99_native.math)
  from r99_month_carry import complete_native_month,save as save_r99_carry
  r99_native.complete_native_month=complete_native_month(r99_native,source_tape)
  result['r99_corrected_connection']['complete_native_month']=r99_native.complete_native_month
  if r99_native.complete_native_month and os.environ.get('TL_R99_CARRY_DIRECTORY'):
   result['r99_carry']=save_r99_carry(r99_native,pathlib.Path(os.environ['TL_R99_CARRY_DIRECTORY'])/f'r99_m{month:02}.npz',source_tape)
''').replace('ordinary_plerci_full_teacher_cumulative_m','ordinary_r99_corrected_cumulative_m')
mark=' try: candidate=run(new,h,k,n)';assert src.count(mark)==1
src=src.replace(mark,''' from r99_live_book_port import NativeR99Port
 v16.r99_port=NativeR99Port(new,h,q,month,f,z['s'][:len(f)])
'''+mark)
compile(src,__file__,'exec')
if __name__=='__main__':
 e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None,'prior_book_feedback':()}
 exec(compile(src,e['__file__'],'exec'),e)
