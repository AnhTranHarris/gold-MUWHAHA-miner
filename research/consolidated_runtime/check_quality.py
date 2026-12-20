"""Compare complete protected artifacts, ignoring only new timing metadata."""
import json,sys,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
root=D.parents[1]
sys.path.insert(0,str(root/'recovery'))
from wu50_reference_fingerprint import fingerprint,canonical_json
reference=Path(sys.argv[1]);candidate=Path(sys.argv[2])
a=fingerprint(reference); b=fingerprint(candidate)
r=json.loads((candidate/'receipt.json').read_text())['ln']
timing=r.pop('independent_observer_lane',None)
b['receipts']['account_ln']=hashlib.sha256(canonical_json(r)).hexdigest()
errors={k:[n for n in set(a[k])|set(b[k]) if a[k].get(n)!=b[k].get(n)] for k in ('arrays','files','receipts','tables')}
out=dict(qualified=not any(errors.values()),arrays=len(a['arrays']),files=len(a['files']),receipts=len(a['receipts']),tables=len(a['tables']),differences=errors,excluded_metadata='independent_observer_lane only',observer=timing)
print(json.dumps(out,indent=2))
if not out['qualified']:raise SystemExit(1)
