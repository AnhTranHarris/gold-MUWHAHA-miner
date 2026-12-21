"""Build into an isolated overlay; never mutate protected inherited runtime."""
from pathlib import Path
import sys,subprocess,shutil
d=Path(__file__).resolve().parent
p,s=map(lambda x:Path(x).resolve(),sys.argv[1:]);assert p.is_dir() and not s.exists()
s.mkdir();subprocess.run(["cp","-as",str(p)+"/.",str(s)],check=True)
for name in ("aovl_native.hpp","source_records.hpp","v17_received.hpp","v18_received.hpp","v19_received.hpp","v20_received.hpp","v21_received.hpp","r4_finite.hpp"):
    src=d/name if name!="r4_finite.hpp" else d.parent/"r4_finite_native"/name
    dst=s/name
    if dst.is_symlink():dst.unlink()
    shutil.copy2(src,dst)
t=s/"engine_aovl_native_retention.so"
if t.is_symlink():t.unlink()
subprocess.run(["bash",str(s/".build_native_retention.sh")],check=True)
