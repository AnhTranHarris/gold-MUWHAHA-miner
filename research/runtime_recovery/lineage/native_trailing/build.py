"""Reproduce the exact native catalog generator sequence with an event sink ABI."""
from pathlib import Path
import subprocess,sys,shlex
runtime=Path(sys.argv[1]).resolve();here=Path(__file__).resolve().parent
s=(runtime/'build_h06r4r_event_engine.sh').read_text()
s=s.replace('python add_h06r4r_event_engine.py "$scratch/engine.cpp"','\n'.join(f'python add_h06r4{k}_{name}_engine.py "$scratch/engine.cpp"' for k,name in [('r','event'),('t','fill'),('u','contract'),('w','memory'),('n','hypothesis'),('b','hazard'),('d','surface'),('e','atlas'),('f','sequence')]))
s=s.replace('cd "$(dirname "$0")"','')
s=s.replace('g++ -O2 -std=c++17','python add_hft08_active_guard_engine.py "$scratch/engine.cpp"\npython add_plerci_cliff_observer.py "$scratch/engine.cpp"\npython '+shlex.quote(str(here.parent/'native_cooperation/install_event_stream.py'))+' "$scratch/engine.cpp"\npython '+shlex.quote(str(here.parent/'native_lifecycle/install_live_hft.py'))+' "$scratch/engine.cpp"\npython '+shlex.quote(str(here.parent/'native_protection/install_protection.py'))+' "$scratch/engine.cpp"\npython '+shlex.quote(str(here/'install_trailing.py'))+' "$scratch/engine.cpp"\npython '+shlex.quote(str(here.parent/'execution_event_owner/install.py'))+' "$scratch/engine.cpp"\npython '+shlex.quote(str(here.parent/'source_receipt_owner/install_pair.py'))+' "$scratch/engine.cpp"\npython '+shlex.quote(str(here.parent/'operational_retirement/install_pair.py'))+' "$scratch/engine.cpp"\ng++ -O2 -ffp-contract=off -std=c++17')
s=s.replace('mv "$scratch/engine.so" engine_aovl_h06r4r_event.so','grep " T hg_native_lifecycle_bind$" "$scratch/symbols"\nmv "$scratch/engine.so" engine_native_trailing.so')
subprocess.run(['bash','-s'],input=s,text=True,check=True,cwd=runtime)
