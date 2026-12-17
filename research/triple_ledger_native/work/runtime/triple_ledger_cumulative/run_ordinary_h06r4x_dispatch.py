"""Cumulative ordinary driver, with the repaired 4R callable chain.
The inherited engine, earlier and later consumers remain intact; no fits.
"""
from pathlib import Path
W=Path(__file__).resolve().parent
src=(W/'run_ordinary_h06r4x.py').read_text()
marker=" economic_source,economic_receiver,result['h06r4r']=connect_h06r4r_native(race_source,race_receiver)"
assert src.count(marker)==1
addition='''
 from h06r4r_learner_dispatch import NativeDispatch, OriginalSourceFold, EconomicSource, RaceSource
 h06r4r_dispatch=NativeDispatch(economic_receiver)
 h06r4r_prior=EconomicSource(RaceSource(raw/f'month{month-1:02}.bin',month-1)) if month>1 else None
 result['h06r4r_dispatch']=h06r4r_dispatch.capture(n-1,h06r4r_prior)
 h06r4r_source_fold=OriginalSourceFold(economic_source,h06r4r_prior) if h06r4r_prior is not None else None
 result['h06r4r_dispatch']['native_consumer_reads']=sum(1 for key in economic_receiver.histories for peer in (False,True) for packet in h06r4r_dispatch.consume_native(key,n-1,peer))
'''
src=src.replace(marker,marker+addition).replace('ordinary_h06r4x_m{month}_{n}_receipt.json','ordinary_h06r4x_dispatch_m{month}_{n}_receipt.json')
exec(compile(src,str(W/'run_ordinary_h06r4x.py'),'exec'))
