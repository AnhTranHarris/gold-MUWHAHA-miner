from pathlib import Path
import os,subprocess,shutil
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"rolling120"))
from patch_window import ROOT,generate
D=Path(__file__).resolve().parent.parent/"policy_projection"; WORK=D.parent.parent; P=D.parent/"warm_lifecycle"/"native_overlay_wu40"; C=D.parent/"warm_lifecycle"/"c42_overlay_wu40"
if P.exists():
    # This is an isolated generated directory, not an original source tree.
    if P.is_symlink() or not P.is_dir():raise RuntimeError("unsafe overlay path")
    shutil.rmtree(P)
P.mkdir();C.mkdir(exist_ok=True)
# All original immutable assets are linked; only patched files are materialized.
subprocess.run(['cp','-as',str(ROOT)+'/.' ,str(P)],check=True)
generate(P)
subprocess.run([sys.executable,str(D.parent/"rolling120_learning"/"patch_derived.py"),str(P)],check=True)
subprocess.run([sys.executable,str(D.parent/"source_compact"/"patch_sources.py"),str(P)],check=True)
subprocess.run([sys.executable,str(D.parent/"policy_delta"/"patch_delta.py"),str(P)],check=True)
subprocess.run([sys.executable,str(D.parent/"policy_stream"/"patch_stream.py"),str(P)],check=True)
subprocess.run([sys.executable,str(D/"patch_projection.py"),str(P)],check=True)
subprocess.run([sys.executable,str(D.parent/"warm_lifecycle/patch_recipient_batch.py"),"headers",str(P)],check=True)
subprocess.run([sys.executable,str(D.parent/"warm_lifecycle/patch_dependency_groups.py"),str(P)],check=True)
subprocess.run([sys.executable,str(D.parent/"warm_lifecycle/patch_matured_witness.py"),str(P)],check=True)
shutil.copy2(WORK/'c42/c42/patch_engine.py',C/'patch_engine.py')
s=(P/'parent/advanced_sources/advanced_sources.hpp').read_text()
mark=' bool enabled()const{return active;}'
assert s.count(mark)==1
s=s.replace(mark,mark+'\n bool forward_grow_supported()const{return active&&!families.enabled();}\n void grow_forward(size_t n){if(!forward_grow_supported()||n<frames.size()||n<targets.size())throw std::logic_error("advanced forward growth domain");frames.resize(n);targets.resize(n);}')
(C/'advanced_sources.hpp').write_text(s)
subprocess.run([sys.executable,str(D.parent/'warm_lifecycle/patch_component_state.py'),str(P)],check=True)
if '--prepare' in sys.argv:sys.exit(0)
subprocess.run([sys.executable,str(D.parent/'warm_lifecycle/patch_inference_state.py'),str(P)],check=True)
subprocess.run([sys.executable,str(D.parent/'warm_lifecycle/patch_storage_state.py'),str(P)],check=True)
s=(P/'build_h06r4r_event_engine.sh').read_text()
s=s.replace('python add_h06r4r_event_engine.py "$scratch/engine.cpp"','\n'.join(f'python add_h06r4{k}_{name}_engine.py "$scratch/engine.cpp"' for k,name in [('r','event'),('t','fill'),('u','contract'),('w','memory'),('n','hypothesis'),('b','hazard'),('d','surface'),('e','atlas'),('f','sequence')]))
s=s.replace('cd "$(dirname "$0")"','')
s=s.replace('g++ -O2 -std=c++17','python add_hft08_active_guard_engine.py "$scratch/engine.cpp"\npython add_plerci_cliff_observer.py "$scratch/engine.cpp"\npython "$C42_ROOT/patch_engine.py" "$scratch/engine.cpp"\npython "$HOLD_PARENT/patch_hold.py" "$scratch/engine.cpp"\npython "$HOLD_SOURCE/patch_protected.py" "$scratch/engine.cpp"\npython "$HOLD_SOURCE/patch_menus.py" "$scratch/engine.cpp"\npython "$HOLD_ROOT/patch_performance.py" "$scratch/engine.cpp"\npython "$HOLD_ROOT/patch_protected_growth.py" "$scratch/engine.cpp"\npython "$ROLL_OUT/patch_menu_bounded.py" "$scratch/engine.cpp"\npython "$ROLL_OUT/patch_recipient_batch.py" engine "$scratch/engine.cpp"\ncat "$ROLL_OUT/recovery_boundary.cpp" "$ROLL_OUT/component_state_io.hpp" "$ROLL_OUT/component_state.cpp" "$ROLL_OUT/lifecycle_state.cpp" "$ROLL_OUT/inference_state.cpp" "$ROLL_OUT/storage_state.cpp" >> "$scratch/engine.cpp"\ng++ -O2 -fno-fast-math -ffp-contract=off -std=c++17 -I"$C42_ROOT"')
s=s.replace('mv "$scratch/engine.so" engine_aovl_h06r4r_event.so','mv "$scratch/engine.so" "$ROLL_OUT/engine_storage_state.so"')
s='\n'.join(line+' -lz -lcrypto' if line.startswith('g++ ') else line for line in s.splitlines())+'\n'
env=dict(os.environ,HOLD_SOURCE=str(WORK/'hold_wu03'),HOLD_PARENT=str(WORK/'hold_wu01'),C42_ROOT=str(C),HOLD_ROOT=str(D.parent),ROLL_OUT=str(D.parent/"warm_lifecycle"))
if '--source-only' in sys.argv:
 lines=s.splitlines();i=next(i for i,x in enumerate(lines) if x.startswith('g++ '))
 s='\n'.join(lines[:i]+['cp "$scratch/engine.cpp" "$ROLL_OUT/generated_wu37.cpp"'])+'\n'
else:
 s=s.replace('g++ -O2', 'python "$ROLL_OUT/patch_native_reconstruct.py" "$scratch/engine.cpp"\npython "$ROLL_OUT/patch_native_journal.py" "$scratch/engine.cpp"\npython "$ROLL_OUT/patch_cooperative_recovery.py" "$scratch/engine.cpp"\npython "$ROLL_OUT/patch_upstream_recovery.py" "$scratch/engine.cpp"\ng++ -O2')
 s=s.replace('engine_storage_state.so','engine_wu40_batch.so')
 s=s.replace('g++ -O2 -fno-fast-math', 'g++ -O3 -march=native -fno-fast-math')
 s=s.replace('g++ -O3', 'python "$ROLL_OUT/patch_wu40_batch.py" "$scratch/engine.cpp"\ng++ -O3')
 s=s.replace('g++ -O3', 'cp "$scratch/engine.cpp" "$ROLL_OUT/generated_wu40.cpp"\ng++ -O3')
subprocess.run(['bash','-s'],input=s,text=True,check=True,cwd=P,env=env)
# Build the lossless, single-event forecast transport against the original geometry.
out=D.parent/'warm_lifecycle'
subprocess.run(['g++','-std=c++17','-O3','-fPIC','-shared','-fno-fast-math','-ffp-contract=off',str(out/'observer_forecasts.cpp'),str(out/'observer_packet.cpp'),'-o',str(out/'_observer_forecasts.so')],check=True)
