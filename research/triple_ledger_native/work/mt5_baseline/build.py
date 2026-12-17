from pathlib import Path
import os,subprocess,sys
D=Path(__file__).resolve().parent
W=D.parent/'runtime/triple_ledger_cumulative'
C42=D.parent/'c42/c42'
# Use the original build chain, altering only this separately generated engine.
s=(C42/'build_forward_ln.py').read_text()
s=s.replace("D=Path(__file__).resolve().parent; W=D.parent/'c34/full/triple_ledger_cumulative'; os.chdir(W)",f"D=Path({str(D)!r}); W=Path({str(W)!r}); os.chdir(W)")
s=s.replace('clang++ -O2 -fno-fast-math -ffp-contract=off','g++ -O2 -fno-fast-math -ffp-contract=off')
s=s.replace('python "$C42_ROOT/patch_engine.py" "$scratch/engine.cpp"',f'python "{C42}/patch_engine.py" "$scratch/engine.cpp"\\npython "$C42_ROOT/patch_scenario.py" "$scratch/engine.cpp"')
s=s.replace('engine_forward_ln.so','engine_mt5_baseline.so')
exec(compile(s,'isolated_original_build','exec'))
