"""Compare native chronological source-state replay with the separately archived proposal union."""
from pathlib import Path
import hashlib,json,numpy as np
W=Path(__file__).resolve().parent
native=np.load(W/'v16_live_capture.npz'); archived=np.load(W/'v16_archive_union_fixture.npz')
report=json.loads((W/'v16_receipt.json').read_text()); diag=json.loads((W/'v7_parent_source_diagnostic.json').read_text())
checks={k:bool(np.array_equal(native[k],archived[k])) for k in ('f','dt','t','p','mask')}
assert all(checks.values()),checks
assert report['v16']['status']=='PASS' and report['account_execution_control_identical'] and not report['refit_executed'] and not report['new_trading_authority']
assert diag['source_stream_mismatches']==[0,0]
receipt={'status':'PASS','scope':'Original V6 causal streaming state replay in research-only native engine; January bounded recorded market prefix; no new fit or live authority.','native_union_rows':len(native['f']),'exact_identity_timestamp_side_mask':checks,'parent_side_differences_per_schedule':np.sum(native['p']!=archived['p'],axis=0).tolist(),'provenance_mask_differences_per_schedule':np.sum(native['mask']!=archived['mask'],axis=0).tolist(),'original_source_state_ephemeral_online_updates':True,'persistent_model_updates':False,'actual_execution_control_identical':True,'engine_sha256':hashlib.sha256((W/'engine_aovl.so').read_bytes()).hexdigest(),'native_receipt':report,'independent_v7_diagnostic':diag}
(W/'v16_source_state_parity_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({k:v for k,v in receipt.items() if k not in ('native_receipt','independent_v7_diagnostic')},indent=2))
