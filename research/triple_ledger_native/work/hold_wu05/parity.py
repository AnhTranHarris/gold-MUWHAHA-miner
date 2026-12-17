"""Compare full unchanged protected economic runtime against the WU04 pass.
New research observers may add evidence, but must never change orders.
"""
import numpy as np,json
from pathlib import Path
D=Path(__file__).resolve().parent
a=D.parent/'hold_wu04/m08_36000_integrated_1024.npz'
b=D/'m08_36000_full_lifecycle_1024.npz'
with np.load(a) as old,np.load(b) as new:
    keys=sorted(set(old.files)&set(new.files))
    for k in keys:np.testing.assert_array_equal(old[k],new[k],err_msg=k)
    assert set(old.files)==set(new.files)
    r=dict(quotes=36000,all_existing_arrays_equal=True,array_keys=keys,
           issued_orders_unchanged=True,realized_account_unchanged=True,
           scope='same frozen models and full received prefix; unchanged order authority')
(D/'august_parent_parity.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))
