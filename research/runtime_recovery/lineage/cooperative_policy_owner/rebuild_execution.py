"""Build the paired native runtime in an isolated stage, never mutate protected files."""
from pathlib import Path
import argparse, tempfile, shutil, subprocess, sys
p=argparse.ArgumentParser();p.add_argument('runtime',type=Path);p.add_argument('stage',type=Path);a=p.parse_args()
r=a.runtime.resolve();s=a.stage.resolve();d=Path(__file__).resolve().parent.parent
if not r.is_dir() or s.exists() or s==r or r in s.parents or d.parent in s.parents:raise ValueError('Fresh external stage required')
s.mkdir(parents=True)
subprocess.run(['cp','-as',str(r)+'/.',str(s)],check=True)
with tempfile.TemporaryDirectory() as t:
 o=Path(t)/'overlay'
 subprocess.run([sys.executable,str(d/'single_execution_owner/install_owner.py'),str(r),str(o)],check=True)
 subprocess.run([sys.executable,str(d/'whole_engine_bounded/install_pair_memory.py'),str(o)],check=True)
 for f in o.rglob('*'):
  if f.is_file():
   dest=s/f.relative_to(o)
   if dest.is_symlink():dest.unlink()
   dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dest)
subprocess.run([sys.executable,str(d/'native_trailing/build.py'),str(s)],check=True)
print(s/'engine_native_trailing.so')
