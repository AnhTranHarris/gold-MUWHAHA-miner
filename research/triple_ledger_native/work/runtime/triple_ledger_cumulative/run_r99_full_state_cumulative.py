"""Add complete R99 callback carry to the existing chronological driver.
No training, residual inference, calibration selection, or order authority.
Run in the complete hash-verified parent assembly with its original arguments.
"""
import pathlib
import run_r99_chronological_cumulative as parent
src=parent.src
# Rebind actual construction, not just a standalone helper.
mark='from r99_chronological_assembly import CarryStore,ChronologicalR99,NativeCalibration,ForwardR99'
assert src.count(mark)==1
src=src.replace(mark,'''from r99_chronological_assembly import ChronologicalR99,ForwardR99
 from r99_state_transport import FullStateCarryStore as CarryStore,FullStateCalibration as NativeCalibration,preceding_calibration''')
# Expose the exact previous-month calibration transport to future authorized
# consumers; deliberately do not execute any independent fitting/forecasting.
mark='  r99_forward=ForwardR99(r99_chronology)'
assert src.count(mark)==1
src=src.replace(mark,mark+'''
  from functools import partial
  r99_forward.preceding_calibration=partial(preceding_calibration,r99_store,month)
  result['r99_full_state_transport']={'schema':'r99-native-carry-v2','original_policy_outputs':32,'reservation_slots':[2,2,3],'preceding_calibration_bound':True,'fit_called':False,'authority_changed':False}
''')
src=src.replace('ordinary_r99_chronological_cumulative_m','ordinary_r99_full_state_cumulative_m')
compile(src,__file__,'exec')
if __name__=='__main__':
    e={'__file__':str(pathlib.Path(__file__).resolve()),'__name__':'__main__','prior_memory_states':(),'prior_hypothesis_states':(),'prior_surface_states':None,'prior_atlas_states':None,'prior_book_feedback':()}
    exec(compile(src,e['__file__'],'exec'),e)
