from pathlib import Path
import subprocess, hashlib, os
D=Path(__file__).resolve().parents[1]/'c42/c42'; OUT=Path(__file__).resolve().parent; PARENT=OUT.parent/"hold_wu01"; W=D.parent/'c34/full/triple_ledger_cumulative'; os.chdir(W)
header=W/'parent/advanced_sources/advanced_sources.hpp'
s=header.read_text(); mark=' bool enabled()const{return active;}'
assert s.count(mark)==1
# Only storage. Scheduled file-backed family banks are explicitly not generalized here.
s=s.replace(mark,mark+'\n bool forward_grow_supported()const{return active&&!families.enabled();}\n void grow_forward(size_t n){if(!forward_grow_supported()||n<frames.size()||n<targets.size())throw std::logic_error("advanced forward growth domain");frames.resize(n);targets.resize(n);}')
(D/'advanced_sources.hpp').write_text(s)
s=(W/'build_h06r4r_event_engine.sh').read_text()
s=s.replace('python add_h06r4r_event_engine.py "$scratch/engine.cpp"','\n'.join(f'python add_h06r4{k}_{name}_engine.py "$scratch/engine.cpp"' for k,name in [('r','event'),('t','fill'),('u','contract'),('w','memory'),('n','hypothesis'),('b','hazard'),('d','surface'),('e','atlas'),('f','sequence')]))
s=s.replace('cd "$(dirname "$0")"','')
s=s.replace('g++ -O2 -std=c++17','python add_hft08_active_guard_engine.py "$scratch/engine.cpp"\npython add_plerci_cliff_observer.py "$scratch/engine.cpp"\npython "$C42_ROOT/patch_engine.py" "$scratch/engine.cpp"\npython "$HOLD_PARENT/patch_hold.py" "$scratch/engine.cpp"\npython "$HOLD_SOURCE/patch_protected.py" "$scratch/engine.cpp"\npython "$HOLD_SOURCE/patch_menus.py" "$scratch/engine.cpp"\npython "$HOLD_ROOT/patch_performance.py" "$scratch/engine.cpp"\npython "$HOLD_ROOT/patch_protected_growth.py" "$scratch/engine.cpp"\ng++ -O2 -fno-fast-math -ffp-contract=off -std=c++17 -I"$C42_ROOT"')
s=s.replace('mv "$scratch/engine.so" engine_aovl_h06r4r_event.so','mv "$scratch/engine.so" "$HOLD_ROOT/engine_protected_population.so"')
os.environ['HOLD_SOURCE']=str(OUT.parent/'hold_wu03');os.environ['HOLD_PARENT']=str(PARENT);os.environ['C42_ROOT']=str(D);os.environ['HOLD_ROOT']=str(OUT);subprocess.run(['bash','-s'],input=s,text=True,check=True)
