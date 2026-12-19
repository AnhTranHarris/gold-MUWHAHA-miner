"""Recover only delivery-key order from existing causal owner checkpoint.
Do not deserialize any model predictions or report rows."""
import gzip,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'work/lifecycle_population'),str(ROOT/'work/runtime/triple_ledger_cumulative')]
from warm_lifecycle.downstream_owner_checkpoint import read,dec,line
import json
folder=Path(sys.argv[1])
for p in sorted(folder.glob('wu37_offers_*.jsonl')):
 end=int(p.stem.split('_')[-1]);d={}
 with gzip.open(folder/f'wu31_downstream_{end}.gz','rb') as f:
  _,_,n=read(f)
  for _ in range(n):
   owner,fields=read(f)
   if owner not in ('r','s') and 's_order' in d and 'r_order' in d:break
   for name in fields:
    nm,kind,count=read(f);assert nm==name
    if kind=='map':
     f.readline()
     if (owner,name) in (('r','last_packet'),('s','last')):
      # Decode only the serialized mapping key; never decode forecast payload.
      data=[]
      for _ in range(count):
       x=json.loads(f.readline());assert x[0]=='tuple'
       data.append(dec(x[1][0]))
      d[owner+'_order']=data
     else:
      for _ in range(count):f.readline()
    elif kind=='list':
     for _ in range(count):f.readline()
    elif kind!='value':raise ValueError(kind)
 assert sorted(d)==['r_order','s_order']
 (folder/f'wu37_recipient_order_{end}.json').write_bytes(line(d))
 print(end,{k:len(v) for k,v in d.items()})
