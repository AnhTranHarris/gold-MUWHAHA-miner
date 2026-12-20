"""Fail closed if even one original opportunity or trade differs."""
from pathlib import Path
import json,numpy as np
H=Path(__file__).resolve().parent
result={}
for m,o,n in [(2,3000000,12000),(9,5015135,8000)]:
 stem=H/f'm{m:02}_{o}_{n}';a=np.load(str(stem)+'_reference.npz');b=np.load(str(stem)+'_native.npz')
 r=json.loads(Path(str(stem)+'_reference.json').read_text());s=json.loads(Path(str(stem)+'_native.json').read_text())
 assert r['source_sha256']==s['source_sha256'] and r['offers']==s['offers'] and r['entries']==s['entries']
 errors={};exact=[]
 for k in a.files:
  if k not in b.files:raise AssertionError(k)
  x,y=a[k],b[k]
  if k in ('x','branch','adviser_values'):
   np.testing.assert_allclose(x,y,rtol=3e-5,atol=3e-5);errors[k]=float(np.max(abs(x-y))) if x.size else 0.
  else:np.testing.assert_array_equal(x,y);exact.append(k)
 assert r['external_offer_rows_supplied']==s['external_offer_rows_supplied']==0
 result[str(m)]=dict(quotes=n,offset=o,offers=r['offers'],entries=r['entries'],source_mask_max=int(a['raw_mask'].max()),exact_fields=exact,numeric_max_abs=errors,ref_qps=r['qps_including_startup'],native_qps=s['qps_including_startup'],source_native_adviser_calls=s.get('native_adviser_calls'),source_native_r99_calls=s.get('native_r99_calls'),boundary_basis_calls=s.get('native_r99_boundary_fallbacks'),max_loss_fields=s['route_bank']['valid_fields_by_book'][2],raw_quote_sha256=r['source_sha256'])
print(json.dumps(result,indent=2));(H/'live_grade.json').write_text(json.dumps(result,indent=2)+'\n')
