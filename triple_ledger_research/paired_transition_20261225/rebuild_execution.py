"""Build the paired native runtime in an isolated stage, never mutate protected files."""
from pathlib import Path
import argparse, tempfile, shutil, subprocess, sys
p=argparse.ArgumentParser();p.add_argument('runtime',type=Path);p.add_argument('stage',type=Path);p.add_argument('--learning-qc',action='store_true');p.add_argument('--prepare-only',action='store_true');p.add_argument('--clang-library',default='/usr/lib/llvm-19/lib/libclang-19.so.1');a=p.parse_args()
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
# Preserve the prior validated compiler-resolved context owner on every
# paired rebuild. Building the legacy generator directly reintroduces 83
# global-state swaps per scope entry/exit and is forbidden.
subprocess.run([sys.executable,str(d/'native_trailing/build.py'),str(s),'--prepare-only'],check=True)
subprocess.run([sys.executable,str(d/'context_owner/rewrite_context.py'),str(s),'--clang-library',a.clang_library],check=True)
subprocess.run([sys.executable,str(d/'cooperative_route_owner/install_execution.py'),str(s/'generated/engine.cpp')],check=True)
subprocess.run([sys.executable,str(d/'bounded_event_owner/install_slot_virtual.py'),str(s)],check=True)
if a.prepare_only: sys.exit(0)
subprocess.run([sys.executable,str(d/'paired_transition_owner/apply.py'),str(s)],check=True)
subprocess.run(['bash',str(d/'context_owner/compile_generated.sh'),str(s),str(s/'engine_native_trailing.so'),*(['--learning-qc'] if a.learning_qc else [])],check=True)
symbols=subprocess.check_output(['nm','-C',str(s/'engine_native_trailing.so')],text=True)
if 'GlobalBank::exchange' in symbols or 'tl_context::active' not in symbols:raise RuntimeError('prior native direct context ownership was lost')

print(s/'engine_native_trailing.so')
