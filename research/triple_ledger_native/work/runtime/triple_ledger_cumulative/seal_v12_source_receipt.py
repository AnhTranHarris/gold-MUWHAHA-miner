"""Seal regenerable feature/label bytes after the executed qualification.
Does not execute a model or modify any inherited input."""
from pathlib import Path
import json
from r66_r68_connection import digest
W=Path(__file__).resolve().parent;T=W.parent/'tl_v12_complete_work';S=W.parent/'tl_r66_scratch'
p=W/'v12_chronological_connection_receipt.json';r=json.loads(p.read_text());assert r['status']=='PASS_SOURCE_POPULATION_AND_NATIVE_CHRONOLOGICAL_CONNECTION' and not r['fit_called'] and len(r['source_jobs'])==64
paths={}
for m in range(1,10):
 for kind in ('native','event'):
  x=(T if m==1 else S)/f'dc{m}.{kind}';paths[x.name]=digest(x)
  x=T/f'path{m}.{kind}';paths[x.name]=digest(x)
r['derived_feature_hashes']=paths;r['source_population_receipt_sha256']=digest(W/'v12_original_source_windows_receipt.json');r['sample_identity_sha256']=digest(W/'v12_original_sample_identities.npz');p.write_text(json.dumps(r,indent=2)+'\n')
