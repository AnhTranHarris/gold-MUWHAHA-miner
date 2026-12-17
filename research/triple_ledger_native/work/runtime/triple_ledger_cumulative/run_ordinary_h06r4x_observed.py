"""Cumulative ordinary replay with 4R original calibration and observed prefix consumer.
No fitting or order authority. Earlier and later consumers remain active.
"""
from pathlib import Path
W=Path(__file__).resolve().parent
# The existing driver uses textual substitution of the original ordinary driver.
# Replace its dispatch class at the point of construction, retaining all calls.
src=(W/'run_ordinary_h06r4x_complete_calibration.py').read_text()
marker=' from h06r4r_complete_calibration import CompleteDispatch\\n h06r4r_dispatch=CompleteDispatch(economic_receiver)'
assert src.count(marker)==1
src=src.replace(marker,' from h06r4r_observed_consumer import ObservedDispatch\\n h06r4r_dispatch=ObservedDispatch(economic_receiver)')
marker=" result['h06r4r_dispatch']['connection_witness']='NONEMPTY_NATIVE' if result['h06r4r_dispatch']['native_consumer_reads'] else 'SMOKE_ONLY_NO_NATIVE_RECORDS'"
assert src.count(marker)==1
src=src.replace(marker,marker+"\n result['h06r4r_dispatch']['observed_prefix']=h06r4r_dispatch.verify_observed(n-1)")
src=src.replace('ordinary_h06r4x_complete_calibration_m{month}_{n}_receipt.json','ordinary_h06r4x_observed_m{month}_{n}_receipt.json')
exec(compile(src,str(W/'run_ordinary_h06r4x_complete_calibration.py'),'exec'))
