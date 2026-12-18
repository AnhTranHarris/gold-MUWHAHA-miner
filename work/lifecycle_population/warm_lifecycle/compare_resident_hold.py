"""Apply the established complete parity comparator to any decision month.
Also check the WU13/WU14 protected source dependency and witness receipts.
"""
import json,sys
from pathlib import Path
R,C=map(Path,sys.argv[1:3])
r,c=[json.loads((p/'receipt.json').read_text()) for p in (R,C)]
assert r['month']==c['month'] and r['quotes']==c['quotes']
for key in ('dependency_groups','matured_witness','original_source_callbacks','reference_checks',
            'original_fold_local_initialization','native_specialist_mode','loss_entry_authority',
            'mode','profit_weight','fit_called','retrospective_direction','external_offer_rows_supplied'):
    assert r[key]==c[key],key
folder=f"m{r['month']:02}_{r['quotes']}_menus"
p=Path(__file__).with_name('compare_state_reuse.py')
s=p.read_text();assert s.count('m08_30000_menus')==2
s=s.replace('m08_30000_menus',folder)
exec(compile(s,str(p),'exec'))
