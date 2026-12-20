from pathlib import Path
import sys,subprocess,shutil
d=Path(__file__).resolve().parent
p,s=map(lambda x:Path(x).resolve(),sys.argv[1:]);assert p.is_dir() and not s.exists()
s.mkdir();subprocess.run(["cp","-as",str(p)+"/.",str(s)],check=True)
for source,target in [("source_records.hpp","source_records.hpp"),("aovl_native_records.hpp","aovl_native.hpp")]:
 t=s/target
 if t.is_symlink():t.unlink()
 shutil.copy2(d/source,t)
# private output, never overwrite inherited binary
t=s/"engine_aovl_native_retention.so"
if t.is_symlink():t.unlink()
subprocess.run(["bash",str(s/".build_native_retention.sh")],check=True)
