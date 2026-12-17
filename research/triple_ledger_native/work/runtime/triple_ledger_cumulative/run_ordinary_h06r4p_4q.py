"""Ordinary cumulative connection through H06R4P and H06R4Q.
Use exact protected execution receipt request ordinals for Actual paths.
No fits, new trading authority, source-model replacement or research overrides.
"""
from pathlib import Path
W=Path(__file__).resolve().parent
src=(W/'run_ordinary_h06r4c_4j.py').read_text()
marker=" h06r_histories,result['h06r4c_4j']=connect_h06r4c_4j(new,h,book_inputs,source_tape,month,n-1)"
assert src.count(marker)==1
addition="""
 from h06r4p_pretraining import connect_h06r4p_native
 trace_source,trace_receiver,result['h06r4p']=connect_h06r4p_native(new,h,book_inputs,source_tape,month,n-1)
 from h06r4q_pretraining import connect_h06r4q_native
 race_source,race_receiver,result['h06r4q']=connect_h06r4q_native(new,h,book_inputs,source_tape,month,n-1,candidate[1],trace_source)
"""
src=src.replace(marker,marker+addition).replace('ordinary_h06r4c_4j_m{month}_{n}_receipt.json','ordinary_h06r4p_4q_m{month}_{n}_receipt.json')
exec(compile(src,str(W/'run_ordinary_h06r4c_4j.py'),'exec'))
