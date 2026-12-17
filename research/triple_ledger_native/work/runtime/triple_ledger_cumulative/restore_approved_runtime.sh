#!/usr/bin/env bash
# Restore preserved dependencies only. Existing cumulative changes are not overwritten.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$here")
archives=${1:?usage: bash restore_approved_runtime.sh /directory/containing/archives}
parts=()
for i in $(seq -w 1 20); do
  part="$archives/TL_CONSOLIDATED_NATIVE_20261212.tar.zst.part${i}.bin"
  test -f "$part" || { echo "Missing original base part: $part" >&2; exit 1; }
  parts+=("$part")
done
parent="$archives/HybridGate_Clean_WHATIF_V5_R03_Corrected_CHECKPOINT_20261201.zip"
test -f "$parent"
cat "${parts[@]}" | zstd -dc | tar -x --skip-old-files --no-same-owner --no-same-permissions -C "$root" -f -
python - "$parent" "$root/V5R03_PROTECTED" <<'PY'
from pathlib import Path
import hashlib, sys, zipfile
archive=Path(sys.argv[1]); target=Path(sys.argv[2]); target.mkdir(exist_ok=True)
with archive.open('rb') as f:
    if hashlib.file_digest(f,'sha256').hexdigest()!='e144b0a75cb2875d2ab5c34301b5fd31f03759d0a3bef1603824ba7a5d8faf20':
        raise ValueError('Protected source archive differs from original pin')
with zipfile.ZipFile(archive) as z:
    for entry in z.infolist():
        dest=target/entry.filename
        if not dest.resolve().is_relative_to(target.resolve()): raise ValueError('Invalid archive path')
        if entry.is_dir(): dest.mkdir(parents=True,exist_ok=True); continue
        if dest.exists(): continue
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f: f.write(z.read(entry))
PY
test -f "$here/original_v2/fit_receipt.json"
test -f "$here/engine_aovl_source_state_research.so"
test -f "$root/V5R03_PROTECTED/native/spool.py"
printf '%s\n' 'Approved base and protected runtime dependencies restored; existing files retained.'
