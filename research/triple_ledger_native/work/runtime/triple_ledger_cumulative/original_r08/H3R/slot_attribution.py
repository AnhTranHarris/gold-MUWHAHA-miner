"""Retrospective ordinal attribution of changed admissions, not a causal runtime predictor."""
from pathlib import Path
import json,csv,numpy as np
D=Path(__file__).resolve().parent
R=json.loads((D/'grade_receipt.json').read_text());P=json.loads((D/'plan.json').read_text());rows=[]
for p in P:
 if p['id'] not in R['accepted_evaluation']:continue
 d=D/'evidence'/p['id'];r=json.loads((d/'receipt.json').read_text());i,j=r['target'];z=np.load(d/'control.npz');o=z['o'];f=z['f'];u=o[:,14]>0
 for b in r['branches']:
  a=np.load(d/(b['name']+'.npz'))['o'];v=a[:,14]>0;other=np.arange(len(o))!=i
  new=v&~u&other;removed=u&~v&other;earlier=int(a[i,1]);old=int(o[i,1]);lo=min(earlier,old);hi=max(earlier,old)
  # Ordinal bounds, no same-quote sequencing assumptions. Entry anchors coincide with recorded admission fills in this replay.
  cats={'before':f<lo,'inside':(f>lo)&(f<hi),'boundary':(f==lo)|(f==hi),'after':f>hi}
  out=dict(id=p['id'],side=r['side'],policy=b['variant'],target_exit_shift_quotes=earlier-old)
  for n,m in cats.items():
   out[n+'_new_count']=int((new&m).sum());out[n+'_new_net']=int(a[new&m,5].sum());out[n+'_removed_count']=int((removed&m).sum());out[n+'_removed_effect']=-int(o[removed&m,5].sum())
  assert sum(out[n+'_new_count'] for n in cats)==new.sum();assert sum(out[n+'_removed_count'] for n in cats)==removed.sum();rows.append(out)
with (D/'slot_attribution.csv').open('w') as f: w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
for k in [7,9,10]:
 a=[r for r in rows if r['policy']==k];s={n:sum(r[n] for r in a) for n in rows[0] if n not in ('id','side','policy','target_exit_shift_quotes')};print(k,s)
