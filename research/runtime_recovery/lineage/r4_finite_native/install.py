from pathlib import Path
import sys,subprocess
d=Path(__file__).resolve().parent
p,s=map(lambda x:Path(x).resolve(),sys.argv[1:]);assert p.is_dir() and not s.exists()
s.mkdir();subprocess.run(["cp","-as",str(p)+"/.",str(s)],check=True)
subprocess.run([sys.executable,str(d/'patch_owner.py'),str(s)],check=True)
t=s/"engine_aovl_native_retention.so"
if t.is_symlink():t.unlink()
subprocess.run(["bash",str(s/".build_native_retention.sh")],check=True)
