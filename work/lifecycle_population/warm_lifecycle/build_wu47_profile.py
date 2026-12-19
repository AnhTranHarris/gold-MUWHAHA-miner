"""Rebuild the diagnostic-only full role timing engine from WU40 source."""
from pathlib import Path
import shlex, subprocess, sys
w=Path(__file__).resolve().parent;p=w/'native_overlay_wu40';c=w/'c42_overlay_wu40'
out=w/'generated_wu47_profile.cpp';out.write_bytes((w/'generated_wu40.cpp').read_bytes())
subprocess.run([sys.executable,str(w/'patch_wu40_native_profile.py'),str(out)],check=True)
base=next(l for l in (p/'build_h06r4r_event_engine.sh').read_text().splitlines() if l.startswith('g++ '))
base=base.replace('g++ -O2','g++ -O3 -march=native -fno-fast-math -ffp-contract=off').replace('-std=c++17','-std=c++17 -I'+shlex.quote(str(c))).replace('"$scratch/engine.cpp"',shlex.quote(str(out))).replace('"$scratch/engine.so"',shlex.quote(str(w/'engine_wu40_native_profile.so')))+' -lz -lcrypto'
subprocess.run(['bash','-c','P="$PWD/parent"; A="$PWD/addenda/advanced_sources/advisers"; '+base],cwd=p,check=True)
