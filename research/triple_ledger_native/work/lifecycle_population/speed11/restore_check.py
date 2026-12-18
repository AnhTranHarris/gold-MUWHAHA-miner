"""Minimal restart prerequisites for the pinned January engineering runner.
Uses the existing original model/tape assets; does not create or alter them.
Raises instead of attempting to repair unqualified trading state.
"""
from pathlib import Path
import hashlib,json,importlib
D=Path(__file__).resolve().parent;W=D.parent.parent
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    expected={'numpy':'2.3.5','scipy':'1.17.0','torch':'2.6.0+cpu','sklearn':'1.8.0','numba':'0.68.1','lightgbm':'4.7.0'}
    for name,version in expected.items():
        got=importlib.import_module(name).__version__
        if got!=version:raise RuntimeError(f'{name}: expected {version}, got {got}')
    # If this package includes the original scope receipt, verify the exact
    # restored parent inputs; fallback to the actual parent launcher pins.
    scope=D.parent/'speed10_qc/candidate/restart_scope.json'
    if scope.exists():
        for name,digest in json.loads(scope.read_text())['sources'].items():
            p=W/name
            if not p.is_file() or sha(p)!=digest:raise RuntimeError(f'Unqualified parent file: {p}')
    src=W/'runtime/triple_ledger_cumulative'
    for path in (src/'original_v2/fit_receipt.json',src/'transition_received.so',W/'c42/c42/forward_ln_v21_trajectory.py',W/'coinexx_r9_chronological/src/coinexx_r9/engine.py'):
        if not path.is_file():raise RuntimeError(f'Missing original project asset: {path}')
    pin=json.loads((W/'native_profit_baseline/nine_month_tapes.json').read_text())['1']
    tape=W/'runtime/tl_range05_scratch/raw/month01.bin'
    if tape.stat().st_size!=pin['quotes']*16 or sha(tape)!=pin['sha256']:raise RuntimeError('Unqualified January input tape')
    print('Pinned January engineering prerequisites verified.')
if __name__=='__main__':main()
