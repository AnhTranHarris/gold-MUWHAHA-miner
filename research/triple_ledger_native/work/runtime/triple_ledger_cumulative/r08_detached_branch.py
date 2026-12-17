"""Original July account-branch producer, isolated from trading handles.
Only filesystem paths are rebound. No fitting and no active trading policy.
Run an original H3R experiment in its own process; do not identify source
research-arm IDs with Triple Ledger book IDs.
"""
from pathlib import Path
import importlib.util, os, sys, runpy, subprocess, json, hashlib
W=Path(__file__).resolve().parent; S=W/'original_r08'; D=S/'branch_native'

def _load(name,path,replacements):
    source=path.read_text()
    for a,b in replacements.items():
        if source.count(a)!=1:raise RuntimeError('unexpected original path contract: '+a)
        source=source.replace(a,b)
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod
    exec(compile(source,str(path),'exec'),mod.__dict__)
    return mod

def run_original(raw,bridge,output,*,start,side,capital,latency,entries,age_band_min=0):
    """Launch original same-prefix research in a separate account/process.
    Only the original July fallback schedule and original frozen priors apply.
    The caller may use completed outcomes only, with their original source role.
    """
    if side not in (0,1) or entries<=10 or not start.startswith('2026-07-'):raise ValueError('original July research contract')
    output=Path(output).resolve()
    if output.exists():raise FileExistsError(output)
    cmd=[sys.executable,str(Path(__file__).resolve()),str(Path(raw).resolve()),str(Path(bridge).resolve()),str(output),str(entries)]
    env=dict(os.environ,START_TS=start,SIDE=str(side),CAPITAL=str(capital),LATENCY=str(latency),AGE_BAND_MIN=str(age_band_min))
    subprocess.run(cmd,check=True,env=env)
    return json.loads((output/'receipt.json').read_text())

def _worker(raw,bridge,output,entries):
    raw=Path(raw);bridge=Path(bridge);q=raw/'month07.bin'
    with q.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
    if actual!='2dead821ea2cca9089715c36bc6b06e8fe4fa3eefd7f13b1a0535ae5f5574bc8':raise ValueError('original July quote pin')
    if float((bridge/'args7').read_text().split()[0])!=1:raise ValueError('original July fallback required')
    sys.path.insert(0,str(D))
    _load('inference_helpers',D/'inference_helpers.py',{
      "'/tmp/hg_integrated/models'":repr(str(W/'original_hft')),
      "'/tmp/hg_integrated/root'":repr(str(W/'original_plerci')),
      "'/tmp/hg_entryfix/raw'":repr(str(raw)),"'/tmp/hg_feedback/bridge'":repr(str(bridge))})
    _load('entry_assembly',D/'entry_assembly.py',{"'/tmp/hg_entryfix/raw'":repr(str(raw)),"'/tmp/hg_feedback/bridge'":repr(str(bridge))})
    sys.argv=[str(S/'H3R/collect.py'),str(D),str(output),str(S/'H'),str(entries)]
    runpy.run_path(str(S/'H3R/collect.py'),run_name='__main__')

if __name__=='__main__':_worker(*sys.argv[1:])
