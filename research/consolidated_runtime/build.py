"""Compile the maintained single consolidated C++ source (no patch generation)."""
from pathlib import Path
import subprocess
D=Path(__file__).resolve().parent
W=D.parent/'lifecycle_population/warm_lifecycle'
overlay=W/'native_overlay_wu40'
cmd=next(l for l in (overlay/'build_h06r4r_event_engine.sh').read_text().splitlines() if l.startswith('g++ '))
cmd=cmd.replace('g++ -O2','g++ -O3 -march=native -fno-fast-math -ffp-contract=off').replace('"$scratch/engine.cpp"',str(D/'runtime.cpp')).replace('"$scratch/engine.so"',str(D/'runtime.so'))
cmd=cmd.replace('-I"$PWD"','-I"'+str(W/'c42_overlay_wu40')+'" -I"'+str(W.parent)+'" -I"$PWD"').replace("-Wl,-rpath,'$ORIGIN'","-Wl,-rpath,'$ORIGIN' -Wl,-rpath,'"+str(overlay)+"'")
cmd+=' -lz -lcrypto'
subprocess.run(['bash','-c','P="$PWD/parent"; A="$PWD/addenda/advanced_sources/advisers"; '+cmd],cwd=overlay,check=True)
