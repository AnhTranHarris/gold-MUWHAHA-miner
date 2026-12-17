"""Ordinary cumulative driver: inherited V1–V21 and lifecycle, H02/H03,
then original H04–H06 pretraining consumers. No changes to execution source."""
from pathlib import Path
W=Path(__file__).resolve().parent
src=(W/'run_ordinary_lifecycle.py').read_text();marker=" result['range05_native']=range05.capture_native(n-1)"
assert src.count(marker)==1
addition="""
 from ordinary_h02_connection import connect_h02_native
 h02_reference,h02_learning,result['h02']=connect_h02_native(new,h,book_inputs,source_tape,month,n-1)
 from ordinary_h03_connection import connect_h03_native
 h03_source,h03_learning,result['h03']=connect_h03_native(new,h,book_inputs,source_tape,month,n-1)
 from holding_h04_h05_h06_connection import connect_h04_h05_h06
 holding_histories,result['h04_h05_h06']=connect_h04_h05_h06(new,h,book_inputs,source_tape,month,n-1)
"""
src=src.replace(marker,marker+addition).replace("f'ordinary_lifecycle_m{month}_{n}_receipt.json'","f'ordinary_h04_h05_h06_m{month}_{n}_receipt.json'")
exec(compile(src,str(W/'run_ordinary_lifecycle.py'),'exec'))
