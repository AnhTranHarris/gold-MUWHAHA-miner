"""Compare the complete chronological engineering receipts, not historical optimization."""
import json,hashlib,pathlib,sys
import numpy as np
D=pathlib.Path(__file__).resolve().parent
a=D/'full30k_A';b=D/'full30k_B'
A=json.load(open(a/'receipt.json'));B=json.load(open(b/'receipt.json'))
assert A['quotes']==B['quotes']==30000 and A['entries']==B['entries']==41
bad=[];arr=0;files=0
for p in a.rglob('*.npz'):
 q=b/p.relative_to(a)
 with np.load(p) as u,np.load(q) as v:
  assert u.files==v.files,(p,'keys');files+=1
  for k in u.files:
   arr+=1
   if u[k].dtype!=v[k].dtype or u[k].shape!=v[k].shape or u[k].tobytes()!=v[k].tobytes():bad.append((str(p.relative_to(a)),k))
same=(a/'trades.csv').read_bytes()==(b/'trades.csv').read_bytes()
assert same and not bad and A['ln']==B['ln']
rolling=D/'rolling30k';R=json.load(open(rolling/'progress.json'))
assert R['received']==30000
rolling_trade_same=(a/'trades.csv').read_bytes()==(rolling/'trades.csv').read_bytes()
d=dict(quote_count=30000,entry_offers=A['offers'],settled_trades=A['entries'],files_compared=files,arrays_exact=arr,trade_bytes_equal=same,downstream_receipts_equal=True,rolling_execution_trade_bytes_equal=rolling_trade_same,rolling_receipt_complete=False,reference_elapsed=A['elapsed_s'],candidate_elapsed=B['elapsed_s'],reference_qps=30000/A['elapsed_s'],candidate_qps=30000/B['elapsed_s'],whole_runtime_improvement_pct=100*(A['elapsed_s']/B['elapsed_s']-1),paired_cadence=B['downstream_exact'],promoted=False,stage_timing_reference=A['inclusive_stage_timing'],stage_timing_candidate=B['inclusive_stage_timing'],native_hold_callbacks=[A['ln']['hold']['counts'],A['ln']['corrective_hold']['counts']],early_events=A['ln']['advanced_early_exit']['events'],account_paths=A['ln']['advanced_account_survivability']['unique_book_paths'],menus=A['ln']['original_lifecycle_recipients']['menu_deliveries'])
p=D/'delivery30k_v2/receipt.json'
if p.exists():
 C=json.load(open(p));d['streaming_candidate']={'receipt_complete':True,'trade_bytes_equal':(a/'trades.csv').read_bytes()==(p.parent/'trades.csv').read_bytes(),'elapsed_s':C['elapsed_s'],'rolling_native':C['ln'].get('rolling_native'),'account_paths':C['ln']['advanced_account_survivability']['unique_book_paths'],'menus':C['ln']['original_lifecycle_recipients'].get('menu_deliveries'),'early_events':C['ln']['advanced_early_exit']['events'],'streaming':C['ln']['original_lifecycle_recipients'].get('streaming')}
else:d['streaming_candidate']={'receipt_complete':False}
(D/'qualification.json').write_text(json.dumps(d,indent=2));print(json.dumps(d,indent=2))
