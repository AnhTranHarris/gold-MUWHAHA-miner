"""Engineering QC: exact native offer and admission equality, and same actual
entry/exit ordinals against the immutable previous baseline."""
from pathlib import Path
import sys,json,hashlib,numpy as np
D=Path(__file__).resolve().parent;p=Path(sys.argv[1]);r=json.loads((p/'receipt.json').read_text());n=r['quotes']
q=np.memmap(D.parent/'runtime/tl_range05_scratch/raw/month01.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')
ref=np.fromfile(D.parent/'runtime/V5R03_PROTECTED/entry_bridge/offers1.bin',dtype=[('decision','<i4'),('fill','<i4'),('parent','i1'),('scores','<f4',(7,2))]);ref=ref[ref['fill']<n]
with np.load(p/'settlement.npz') as z:
 np.testing.assert_array_equal(ref['fill'],z['fills']);np.testing.assert_array_equal(ref['parent'],z['journal'][:,4])
 np.testing.assert_array_equal(z['journal'][:,4]<0,z['journal'][:,7]<0)
 np.testing.assert_array_equal(z['journal'][:,5],z['journal'][:,7])
 assert r['route_bank']['native_publications']==r['route_bank']['valid_fields_by_book']
 assert z['actual_profit'].shape==z['loss'].shape
 np.testing.assert_array_equal(z['actual_profit'][:,:13],z['loss'][:,:13])
 changes=int((z['journal'][:,4]!=z['journal'][:,7]).sum())
comp=json.loads((p/'comparison.json').read_text());assert comp['same_closed_fill_population'] and comp['same_exit_ordinals']
receipt=dict(native_offer_ordinals_equal=True,native_original_direction_equal=True,admission_equal=True,settled_fill_exit_equal=True,offers=len(ref),admitted=int((ref['parent']>=0).sum()),changed_native_offers=changes,prefix_sha256=hashlib.sha256(q[:n].tobytes()).hexdigest(),original_specialist_mode=r['route_bank']['restored_mode'],source_forecast_publications=r['route_bank']['native_publications'])
(p/'qc_exact_checks.json').write_text(json.dumps(receipt,indent=2));print(receipt)
