import sys,json
sys.argv.append('--with34')
from verify_ln34_45_connection import x,a,q,W
from ln34_45_policy_connection import LN3445PolicyReceiver
p=LN3445PolicyReceiver(x);r=p.connect();assert r['origins']==54 and r['lanes']==30 and r['path_deliveries']==1443
for k in p.lanes:
 assert not p.read(k,0)
 assert p.read(k,int(q['t'][-1])+1)
a['bounded_policy_runtime']=r
(W/'ln34_45_full_receipt.json').write_text(json.dumps(a,indent=2,default=int)+'\n');print(json.dumps(r,indent=2,default=int))
