"""Ordinary cumulative driver with native 4R calibration and dual-role inference.
All prior dispatch/consumer calls retained; no fitting.
"""
from pathlib import Path
W=Path(__file__).resolve().parent
src=(W/'run_ordinary_h06r4x_dispatch.py').read_text()
marker=' h06r4r_dispatch=NativeDispatch(economic_receiver)'
assert src.count(marker)==1
src=src.replace(marker,' from h06r4r_complete_calibration import CompleteDispatch\n h06r4r_dispatch=CompleteDispatch(economic_receiver)')
marker=" result['h06r4r_dispatch']['native_consumer_reads']=sum(1 for key in economic_receiver.histories for peer in (False,True) for packet in h06r4r_dispatch.consume_native(key,n-1,peer))"
assert src.count(marker)==1
src=src.replace(marker,marker+'''
 if month<9:
  h06r4r_native_fold=h06r4r_dispatch.fold(EconomicSource(RaceSource(raw/f'month{month+1:02}.bin',month+1)))
  result['h06r4r_dispatch']['native_calibration_contracts']=[]
  for key in economic_receiver.histories:
   for peer in (False,True):
    for trace_only in (False,True):
     d=h06r4r_native_fold.calibration_contract(key,peer,trace_only)
     if d is not None:
      z,hm,em,cm,score=d
      result['h06r4r_dispatch']['native_calibration_contracts'].append(dict(lane=key,peer=peer,trace_only=trace_only,hazard=int(hm.sum()),economic=int(em.sum()),calibration=int(cm.sum()),complete_frontier=h06r4r_native_fold.complete_frontier))
 result['h06r4r_dispatch']['connection_witness']='NONEMPTY_NATIVE' if result['h06r4r_dispatch']['native_consumer_reads'] else 'SMOKE_ONLY_NO_NATIVE_RECORDS'
''')
src=src.replace('ordinary_h06r4x_dispatch_m{month}_{n}_receipt.json','ordinary_h06r4x_complete_calibration_m{month}_{n}_receipt.json')
exec(compile(src,str(W/'run_ordinary_h06r4x_dispatch.py'),'exec'))
