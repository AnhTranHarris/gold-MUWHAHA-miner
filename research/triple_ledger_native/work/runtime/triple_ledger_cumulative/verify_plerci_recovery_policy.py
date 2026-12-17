"""Receipt for original isolated fixed/mixed engines; not a trading promotion."""
import hashlib,json
from plerci_recovery_policy_reference import *
q=qload(2)[:35116]
z=dict(np.load(W/'original_hft/forecast_fixture_2.npz'));e=dict(np.load(W/'original_plerci/forecast_2.npz'))
a=RecoveryPolicyReference(q,z,e,2);rows=[]
for name,v in a.interfaces().items():
 for lat in (0,-2):
  r=a.run(v['mode'],lat,1,cap=100);d=r['diag'];o=r['out']
  rows.append(dict(policy=name,latency=lat,closed=int(r['known'].sum()),diag=d.tolist(),settlement_hash=hashlib.sha256(o.tobytes()).hexdigest(),provenance=r['provenance']))
receipt=dict(month=2,quotes=len(q),offers=len(a.f),quote_hash=hashlib.sha256(memoryview(q)).hexdigest(),scenarios=rows,fit_called=False,authority_changed=False)
(W/'plerci04_07_policy_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('scenarios',len(rows))
