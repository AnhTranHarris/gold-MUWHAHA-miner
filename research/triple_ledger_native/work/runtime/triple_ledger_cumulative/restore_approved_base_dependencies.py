"""Restore specifically missing approved-base dependencies. Never replace a file.
Usage (from restored workspace):
 cat /path/TL_CONSOLIDATED_NATIVE_20261212.tar.zst.part*.bin | zstd -dc | python restore_approved_base_dependencies.py
The original base is already preserved in MT5_MORE. No new raw data or model fit.
"""
import hashlib,json,sys,tarfile
from pathlib import Path
root=Path(__file__).resolve().parent
pins=json.loads((root/'RESTORE_APPROVED_BASE_DEPENDENCIES.json').read_text())['missing_only_members']
missing={k:v for k,v in pins.items() if not (root/k).exists()}
restored=[]
with tarfile.open(fileobj=sys.stdin.buffer,mode='r|') as tar:
    for m in tar:
        rel=m.name.removeprefix('triple_ledger_cumulative/')
        if rel not in missing or not m.isfile():continue
        data=tar.extractfile(m).read()
        if hashlib.sha256(data).hexdigest()!=missing[rel]:raise ValueError(f'Original dependency differs: {rel}')
        with (root/rel).open('xb') as f:f.write(data)
        if m.mode & 0o111:(root/rel).chmod(m.mode & 0o777)
        restored.append(rel);del missing[rel]
if missing:raise FileNotFoundError(f'Base dependencies still absent: {sorted(missing)}')
print(json.dumps({'restored':restored,'existing_files_overwritten':0}))
