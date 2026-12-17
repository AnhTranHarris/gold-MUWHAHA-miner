"""Exact settlement-accounting decomposition, NOT causal attribution to a particular internal mechanism."""
from pathlib import Path
import json,csv
import numpy as np
D=Path(__file__).resolve().parent
report=json.loads((D/'grade_receipt.json').read_text());plan=json.loads((D/'plan.json').read_text());records=[]
for p in plan:
 d=D/'evidence'/p['id'];r=json.loads((d/'receipt.json').read_text());i,j=r['target'];z=np.load(d/'control.npz');o=z['o'];f=z['f'];s=z['s'];u=o[:,14]>0
 for b in r['branches']:
  a=np.load(d/(b['name']+'.npz'))['o'];v=a[:,14]>0;other=np.arange(len(o))!=i
  new=v&~u&other;removed=u&~v&other;shared=v&u&other
  added=int(a[new,5].sum());lost=-int(o[removed,5].sum());changed=int((a[shared,5]-o[shared,5]).sum());assert added+lost+changed==b['downstream_delta_cents'];assert not np.any((new|removed)&(f<j));
  records.append(dict(id=p['id'],partition=p['partition'],accepted=p['id'] in report['accepted_discovery']+report['accepted_evaluation'],side=r['side'],policy=b['variant'],target=b['target_delta_cents'],downstream=b['downstream_delta_cents'],net=b['net_delta_cents'],new_count=int(new.sum()),removed_count=int(removed.sum()),new_net=added,removed_net_effect=lost,shared_net_change=changed,shared_volume_changed=int((a[shared,16]!=o[shared,16]).sum()),shared_exit_changed=int((a[shared,1]!=o[shared,1]).sum()),base_target_net=r['base_target_cents'],loss_avoided=b['gross_loss_avoided_cents'],age_band=r['capture']['snapshot'][11]%6,commits=b['stats'][4],triggers=b['stats'][5],dominated=b['stats'][3],latch_trigger=b['stats'][6]))
with (D/'account_attribution.csv').open('w') as f: w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
summary=[]
for part in ['discovery','evaluation']:
 for pol in [7,9,10]:
  for side in [-1,0,1]:
   a=[r for r in records if r['accepted'] and r['partition']==part and r['policy']==pol and (side==-1 or r['side']==side)]
   s={k:sum(r[k] for r in a) for k in ['target','downstream','net','new_count','removed_count','new_net','removed_net_effect','shared_net_change','shared_volume_changed','shared_exit_changed','loss_avoided','commits','triggers','dominated','latch_trigger']};s.update(partition=part,policy=pol,side=side,branches=len(a),target_gain_account_loss=sum(r['target']>0 and r['net']<0 for r in a),target_loss_account_gain=sum(r['target']<0 and r['net']>0 for r in a));summary.append(s)
(D/'attribution_receipt.json').write_text(json.dumps(summary,indent=2))
print(*[r for r in summary if r['side']==-1],sep='\n')
# Attribution of the actually selected branches in the target-only and decomposed dual policies.
lookup={(r['id'],r['policy']):r for r in records};dec=list(csv.DictReader((D/'decisions.csv').open()));
for n in ['target_only_dual','split_adaptive_dual','agreement_dual']:
 a=[lookup[(r['id'],int(r['policy']))] for r in dec if r['name']==n and int(r['policy'])];print(n,{k:sum(r[k] for r in a) for k in ['target','downstream','net','new_count','removed_count','new_net','removed_net_effect','shared_net_change','shared_exit_changed','shared_volume_changed']})
