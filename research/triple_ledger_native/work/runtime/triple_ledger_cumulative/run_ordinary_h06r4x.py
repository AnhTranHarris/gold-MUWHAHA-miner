"""Cumulative 4X integration, retaining all prior consumers and authority."""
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
 from h06r4r_pretraining import connect_h06r4r_native
 economic_source,economic_receiver,result['h06r4r']=connect_h06r4r_native(race_source,race_receiver)
 from h06r4s_pretraining import connect_h06r4s_native
 transfer_source,transfer_receiver,result['h06r4s']=connect_h06r4s_native(economic_source,economic_receiver)
 from h06r4t_pretraining import connect_h06r4t_native
 r61_trace,r61_receiver,result['h06r4t']=connect_h06r4t_native(new,h,book_inputs,source_tape,month,n-1)
 from h06r4u_pretraining import connect_h06r4u_native
 contract_source,contract_receiver,result['h06r4u']=connect_h06r4u_native(r61_receiver,candidate[1])
 from h06r4v_pretraining import connect_h06r4v_native
 ledger_contract_source,ledger_contract_receiver,result['h06r4v']=connect_h06r4v_native(contract_receiver,trace_source,r61_trace)
 from h06r4w_pretraining import connect_h06r4w_native
 memory_source,memory_receiver,result['h06r4w']=connect_h06r4w_native(ledger_contract_receiver)
 from h06r4x_pretraining import connect_h06r4x_native
 full_contract_source,full_contract_receiver,result['h06r4x']=connect_h06r4x_native(memory_receiver,candidate[1])
"""
src=src.replace(marker,marker+addition).replace('ordinary_h06r4c_4j_m{month}_{n}_receipt.json','ordinary_h06r4x_m{month}_{n}_receipt.json')
exec(compile(src,str(W/'run_ordinary_h06r4c_4j.py'),'exec'))
