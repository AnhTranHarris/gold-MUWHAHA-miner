"""Cumulative ordinary pretraining driver with native H02 recipient binding."""
from pathlib import Path
W=Path(__file__).resolve().parent
src=(W/'run_ordinary_lifecycle.py').read_text()
marker=" result['range05_native']=range05.capture_native(n-1)"
assert src.count(marker)==1
src=src.replace(marker,marker+"\n from ordinary_h02_connection import connect_h02_native\n h02_reference,h02_learning,result['h02']=connect_h02_native(new,h,book_inputs,source_tape,month,n-1)\n")
src=src.replace("f'ordinary_lifecycle_m{month}_{n}_receipt.json'","f'ordinary_h02_m{month}_{n}_receipt.json'")
exec(compile(src,str(W/'run_ordinary_lifecycle.py'),'exec'))
