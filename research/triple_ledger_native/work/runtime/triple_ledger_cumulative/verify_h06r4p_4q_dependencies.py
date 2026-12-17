"""Validate exact original archive pins and internal archive bytes."""
from pathlib import Path
import zipfile,json,hashlib
W=Path(__file__).resolve().parent;A=W.parent;P=W/'original_h06r_cycle4p';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
pins=json.loads((P/'H06R4P/dependencies.json').read_text());found=[]
for name,expected in pins.items():
 candidates=[A/'TL_V16_MASK_REPAIR_WORK/archives'/name,A/name,W/'original_h06r_dependencies'/name]
 p=next((x for x in candidates if x.is_file()),None)
 if p is None:raise FileNotFoundError(name)
 assert sha(p)==expected,name
 with zipfile.ZipFile(p) as z:assert z.testzip() is None,name
 found.append(dict(name=name,sha256=expected,bytes=p.stat().st_size))
archive=A/'HybridGate_H06R_CYCLE4P_4S_EXACT_TRACE_COMPETING_EXECUTION_20261128.zip';assert sha(archive)=='b6afbfbe57f193ea341572c6d3d825d1775fe572bd0f32c1cd6792599312abfc';members=0
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for i in z.infolist():
  if i.is_dir():continue
  assert sha(P/i.filename)==hashlib.sha256(z.read(i)).hexdigest(),i.filename;members+=1
# Archived monthly 4Q report hashes must match the original receipts.
for m in range(1,10):
 d=P/'H06R4Q';rec=json.loads((d/f'complete_{m}.json').read_text());assert all(sha(d/n)==h for n,h in rec.items())
r=dict(archive=archive.name,archive_sha256=sha(archive),archive_members_verified=members,dependency_pins=found,months=9,fit_called=False);(W/'h06r4p_4q_dependency_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r),flush=True)
