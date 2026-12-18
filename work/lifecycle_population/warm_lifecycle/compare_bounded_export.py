import pathlib,sys,json,numpy as np
D=pathlib.Path.cwd()/'work';sys.path[:0]=[str(D/'runtime/triple_ledger_cumulative'),str(D/'hold_wu01'),str(D/'lifecycle_population')]
from warm_lifecycle.report_spool import EvidenceStore
P=D/'lifecycle_population/warm_lifecycle'/(sys.argv[1] if len(sys.argv)>1 else 'qc_normalized30k_v2');B=P/'bounded_export'
R=D/'lifecycle_population/warm_lifecycle/qc_ref30k'
def eq(x,y):return np.array_equal(x,y,equal_nan=True) if x.dtype.kind in 'fc' else np.array_equal(x,y)
with np.load(R/'m08_30000_downstream_early.npz') as ref:
 lookup={tuple(m[:4]):i for i,m in enumerate(ref['meta'])};seen=set();fields=0
 for path in sorted(B.glob('early_*.npz')):
  with np.load(path) as a:
   ids=[tuple(m[:4]) for m in a['meta']];assert not seen.intersection(ids);seen.update(ids);sel=[lookup[i] for i in ids]
   for k in a.files:
    x,y=a[k],ref[k];exp=y[sel] if y.ndim and len(y)==len(lookup) else y
    assert eq(x,exp),(k,x.shape,exp.shape)
    fields+=1
 assert seen==lookup.keys()
 early={'events':len(seen),'shard_fields_exact':fields}
 store=EvidenceStore(P/'research_evidence.sqlite',create=False)
 for k in ref.files:
  if not k.startswith('lane_'):continue
  key=tuple(map(int,k[len('lane_'):].split('_')));a=sorted(store.map(f'early-lane:{key}').values());b=sorted(tuple(ref['meta'][i,:4]) for i in ref[k])
  assert a==b,k
 store.close()
store=EvidenceStore(B/'derived.sqlite',create=False)
with np.load(R/'m08_30000_downstream_account.npz') as r:
 lookup={tuple(x[:3]):i for i,x in enumerate(r['records'])};seen=set();fields=0
 for i,packet in store.map('derived_paths').items():
  ident=tuple(packet['identity']);assert ident not in seen;seen.add(ident)
  refidx=lookup[ident]
  for k,v in packet.items():
   assert eq(v,r[f'{refidx}_{k}']),(ident,k)
   fields+=1
 assert seen==lookup.keys()
 lanes={}
 for (k,origin,ident),i in store.map('derived_lane_membership').items():lanes.setdefault(repr((k,origin)),set()).add(ident)
 for k in r.files:
  if k.startswith('lane_') and k.endswith('_paths'):
   name=str(r[k.replace('_paths','_key')]);assert lanes[name]=={tuple(r['records'][i,:3]) for i in r[k]}
 account={'paths':len(seen),'path_fields_exact':fields,'lane_origins':len(lanes)}
store.close()
z={'early':early,'account':account};print(json.dumps(z,indent=2));(B/'parity.json').write_text(json.dumps(z,indent=2))
