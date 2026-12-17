"""Cumulative ordinary pretraining driver through original 4P."""
from pathlib import Path
W=Path(__file__).resolve().parent
# Extend the earlier cumulative driver without modifying its preserved bytes.
src=(W/'run_ordinary_h06r4c_4j.py').read_text()
marker=" h06r_histories,result['h06r4c_4j']=connect_h06r4c_4j(new,h,book_inputs,source_tape,month,n-1)"
assert src.count(marker)==1
src=src.replace(marker,marker+"\n from h06r4p_pretraining import connect_h06r4p_native\n trace_source,trace_receiver,result['h06r4p']=connect_h06r4p_native(new,h,book_inputs,source_tape,month,n-1)")
src=src.replace('ordinary_h06r4c_4j_m{month}_{n}_receipt.json','ordinary_h06r4p_m{month}_{n}_receipt.json')
exec(compile(src,str(W/'run_ordinary_h06r4c_4j.py'),'exec'))
