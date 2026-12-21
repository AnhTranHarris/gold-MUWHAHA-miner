"""Rebuild isolated native source owner from authenticated cooperative checkpoint."""
from pathlib import Path
import sys,subprocess,shutil
d=Path(__file__).resolve().parent;c=d.parent/'cooperative_event_owner';p,s=map(lambda x:Path(x).resolve(),sys.argv[1:]);assert p.is_dir() and not s.exists()
s.mkdir();subprocess.run(["cp","-as",str(p)+"/.",str(s)],check=True)
for name in ("aovl_native.hpp","source_records.hpp","v17_received.hpp","v18_received.hpp","v19_received.hpp","v20_received.hpp","v21_received.hpp","r4_finite.hpp","v14_received.hpp","v15_received.hpp","native_v1415.hpp","policy_fusion_native.inc"):
    if name in ("v14_received.hpp","v15_received.hpp","native_v1415.hpp","policy_fusion_native.inc"):src=d/name
    elif name=="r4_finite.hpp":src=d.parent/"r4_finite_native"/name
    else:src=c/name
    dst=s/name
    if dst.is_symlink():dst.unlink()
    shutil.copy2(src,dst)
t=s/"engine_aovl_native_retention.so"
if t.is_symlink():t.unlink()
subprocess.run(["bash",str(s/".build_native_retention.sh")],check=True)
