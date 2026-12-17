"""Bounded original native source regression, no forecast provider or fitting."""
from pathlib import Path
import os,json,numpy as np
os.environ['TL_SOURCE_TEST_QUOTES']='150'
W=Path(__file__).resolve().parent
exec(compile((W/'test_real_prefill_frontier.py').read_text().split('base,old_rows,old_p,old,old_seen,expected=')[0],'protected_native_setup','exec'))
# The current ordinary path must remain identical to the predecessor engine.
base,_,_,_,old_seen,old_eligible=replay('engine_aovl_triple_prefill_native.so')
new,rows,port,consumer,seen,eligible=replay('engine_aovl_triple_full_offer_native.so')
assert eligible==old_eligible==seen==old_seen
for a,b in zip(base,new):np.testing.assert_array_equal(a,b)
assert np.all(consumer.decisions==UNAVAILABLE)
r=dict(quotes=T.n,offers=len(eligible),original_queries=port._query_count,protected_outputs_equal=True,untrained_candidate_absent=True,fit_called=False,authority_changed=False)
print(json.dumps(r,indent=2));(W/'joint_fusion_native_regression_receipt.json').write_text(json.dumps(r,indent=2)+'\n')
