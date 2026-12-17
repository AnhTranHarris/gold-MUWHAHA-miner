"""One bounded readiness check for sustained acquisition, never a training pass."""
import argparse, hashlib, json, os, platform, shutil, sys
from pathlib import Path
D=Path(__file__).resolve().parents[1]
W=D.parent/'runtime/triple_ledger_cumulative'
RAW=W.parent/'tl_range05_scratch/raw'
PINS=json.loads((D/'nine_month_tapes.json').read_text())
a=argparse.ArgumentParser()
a.add_argument('--spool-dir',type=Path,required=True)
a.add_argument('--spill-max-gib',type=float,required=True)
a.add_argument('--reserve-gib',type=float,default=8)
a.add_argument('--raw-dir',type=Path,help='Optional directory holding all nine original monthNN.bin files, after restoring the runtime')
args=a.parse_args()
if sys.platform!='linux' or platform.machine()!='x86_64' or sys.version_info[:2]!=(3,12):
    raise SystemExit('Requires Linux x86-64 and Python 3.12; WSL2 is a possible host, not yet hardware-qualified.')
if min(args.reserve_gib,args.spill_max_gib)<=0: a.error('Positive capacity and reserve required')
import numpy,pandas,scipy,sklearn,numba,llvmlite,lightgbm,torch
expected={'numpy':'2.3.5','pandas':'2.2.3','scipy':'1.17.0','sklearn':'1.8.0','numba':'0.68.1','llvmlite':'0.50.0','lightgbm':'4.7.0','torch':'2.16.0+cpu'}
for mod in (numpy,pandas,scipy,sklearn,numba,llvmlite,lightgbm,torch):
    if mod.__version__!=expected[mod.__name__]: raise SystemExit(f'Wrong dependency: {mod.__name__} {mod.__version__}')
for m,p in PINS.items():
    f=(args.raw_dir.resolve() if args.raw_dir else RAW)/f'month{int(m):02}.bin'
    if not f.is_file() or f.stat().st_size!=16*p['quotes']: raise SystemExit(f'Missing/wrong-sized original tape: {f}')
    with f.open('rb') as h: digest=hashlib.file_digest(h,'sha256').hexdigest()
    if digest!=p['sha256']: raise SystemExit(f'Original tape mismatch: {f}')
if args.raw_dir:
    RAW.mkdir(parents=True,exist_ok=True)
    for m in PINS:
        name=f'month{int(m):02}.bin';dst=RAW/name;src=args.raw_dir.resolve()/name
        if dst.exists() and dst.resolve()==src: continue
        if dst.exists(): raise SystemExit(f'Will not overwrite existing tape: {dst}')
        if dst.is_symlink():dst.unlink()
        dst.symlink_to(os.path.relpath(src,RAW))
# Forward wrapper expects this runtime alias. Fix only an absent or broken
# symlink after the user restores on a new machine; never replace an existing tree.
alias=D.parent/'c42/c34/full';target=D.parent/'runtime'
if not alias.exists():
    if not (target/'triple_ledger_cumulative/test_native_forward_entry.py').is_file(): raise SystemExit('Restore the cumulative runtime first')
    alias.parent.mkdir(parents=True,exist_ok=True)
    if alias.is_symlink():alias.unlink()
    alias.symlink_to(os.path.relpath(target,alias.parent),target_is_directory=True)
for f in (D.parent/'c42/c42/engine_forward_ln.so',W/'run_native.py',D/'wu06/native_spill.so',D/'run_wu06.py',D.parent/'c55_wu06/fast_exact.py'):
    if not f.is_file(): raise SystemExit(f'Restore inherited runtime item first: {f}')
spool=args.spool_dir.resolve();spool.mkdir(parents=True,exist_ok=True)
if shutil.disk_usage(spool).free < int((args.spill_max_gib+args.reserve_gib)*2**30):
    raise SystemExit('Insufficient requested spill capacity and storage reserve; select a larger actual local disk.')
if shutil.disk_usage(D).free < int(args.reserve_gib*2**30): raise SystemExit('Evidence destination has insufficient reserve.')
print(json.dumps(dict(ready=True,quotes=sum(x['quotes'] for x in PINS.values()),deps=expected,spool=str(spool),spill_max_gib=args.spill_max_gib,raw_sha256_verified=True,full_month_capacity_proven=False)))
