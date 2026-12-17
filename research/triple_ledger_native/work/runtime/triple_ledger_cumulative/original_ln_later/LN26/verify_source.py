"""Fail closed if pinned inputs differ. Cache checks after selective cache restoration."""
from pathlib import Path
import hashlib,json
P=Path(__file__).resolve().parent;root=P.parent
pins=json.loads((P/'parent_source_pins.json').read_text());pins.update(json.loads((P/'results/cache_fingerprints.json').read_text()));pins['LN_COOP/LN_SIX_MODEL_FORENSIC_COOPERATION_AUDIT_20261126.zip']=json.loads((P/'results/parent_qa.json').read_text())['sha256']
for n,expect in pins.items():
 p=root/n
 if not p.is_file():raise SystemExit(f'MISSING {n}')
 h=hashlib.sha256()
 with p.open('rb') as f:
  while b:=f.read(4<<20):h.update(b)
 if h.hexdigest()!=expect:raise SystemExit(f'HASH MISMATCH {n}')
print(f'PASS: {len(pins)} pinned source files and caches')
