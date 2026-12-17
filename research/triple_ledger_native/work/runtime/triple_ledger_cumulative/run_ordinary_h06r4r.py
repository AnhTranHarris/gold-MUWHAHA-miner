"""Cumulative 4R pretraining integration; all predecessor consumers remain."""
from pathlib import Path
W=Path(__file__).resolve().parent
src=(W/'run_ordinary_h06r4p_4q.py').read_text()
marker=" race_source,race_receiver,result['h06r4q']=connect_h06r4q_native(new,h,book_inputs,source_tape,month,n-1,candidate[1],trace_source)"
assert src.count(marker)==1
src=src.replace(marker,marker+"\n from h06r4r_pretraining import connect_h06r4r_native\n economic_source,economic_receiver,result['h06r4r']=connect_h06r4r_native(race_source,race_receiver)").replace('ordinary_h06r4p_4q_m{month}_{n}_receipt.json','ordinary_h06r4r_m{month}_{n}_receipt.json')
exec(compile(src,str(W/'run_ordinary_h06r4p_4q.py'),'exec'))
