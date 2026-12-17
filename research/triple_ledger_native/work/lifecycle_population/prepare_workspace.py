"""Restore only the repository's expected relative alias; never replace model/data assets."""
from pathlib import Path
import hashlib,json,os
D=Path(__file__).resolve().parent;w=D.parent;runtime=w/'runtime/triple_ledger_cumulative'
alias=w/'c42/c34/full';alias.parent.mkdir(parents=True,exist_ok=True)
if not alias.exists() and not alias.is_symlink():alias.symlink_to('../../runtime',target_is_directory=True)
if alias.resolve()!=runtime.parent.resolve():raise SystemExit('Expected c42/c34/full -> work/runtime; resolve existing alias manually.')
raw=Path(os.environ.get('TL_RAW_DIR',str(runtime.parent/'tl_range05_scratch/raw')))
pins=json.loads((w/'native_profit_baseline/nine_month_tapes.json').read_text())
for m,r in pins.items():
 p=raw/f'month{int(m):02}.bin'
 if not p.is_file() or p.stat().st_size!=r['quotes']*16:raise SystemExit(f'Missing or wrong size tape: {p}')
 with p.open('rb') as f:
  if hashlib.file_digest(f,'sha256').hexdigest()!=r['sha256']:raise SystemExit(f'Wrong tape hash: {p}')
for p in (runtime/'original_v2/fit_receipt.json',runtime/'transition_received.so',w/'native_profit_baseline/wu10/overrides/v6_policy.so',w/'native_profit_baseline/wu10/overrides/v7_policy.so',w/'mt5_baseline/native_spill.so'):
 if not p.exists():raise SystemExit(f'Restore original asset or build dependency: {p}')
print('All nine source tapes verified; existing original dependency assets retained.')
