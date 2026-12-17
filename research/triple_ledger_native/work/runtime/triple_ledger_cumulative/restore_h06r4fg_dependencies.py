"""Restore exact historical dependencies without model fitting or rebuilding protected sources.
Run from the reconstructed cumulative root; source archives must be mounted in its parent.
"""
from pathlib import Path
import hashlib, shutil, subprocess, tempfile, zipfile
import numpy as np
W=Path(__file__).resolve().parent; ROOT=W.parent

def sha(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def require(p,pin):
    if sha(p)!=pin: raise ValueError(f'Original source mismatch: {p}')
def restore_member(z,name,out):
    out.parent.mkdir(parents=True,exist_ok=True)
    b=z.read(name)
    if out.exists():
        if out.read_bytes()!=b: raise ValueError(f'Existing member differs: {out}')
    else: out.write_bytes(b)
def join(paths,out):
    with open(out,'wb') as dst:
        for p in paths:
            with open(p,'rb') as src: shutil.copyfileobj(src,dst)
def restore():
    protected=ROOT/'HybridGate_Clean_WHATIF_V5_R03_Corrected_CHECKPOINT_20261201.zip'
    require(protected,'e144b0a75cb2875d2ab5c34301b5fd31f03759d0a3bef1603824ba7a5d8faf20')
    with zipfile.ZipFile(protected) as z:
        for n in z.namelist():
            if not n.endswith('/'):restore_member(z,n,ROOT/'V5R03_PROTECTED'/n)
    raw=ROOT/'tl_range05_scratch/raw';raw.mkdir(parents=True,exist_ok=True)
    pins={Path(n).name:h for h,n in (line.split() for line in (W/'original_v16/RAW_QUOTES.sha256').read_text().splitlines())}
    with tempfile.TemporaryDirectory() as d:
        t=Path(d);c=t/'restore';subprocess.run(['g++','-O3',str(W/'original_v16/restore.cpp'),'-lz','-o',str(c)],check=True)
        for i in range(1,5):
            p=next(ROOT.glob(f'GoldMuwahaha_R9_TickLog_REAL_TESTER_20260101_000000_part{i:02}_of_10.csv.gz'))
            subprocess.run([str(c),str(p),str(t/f'part{i:02}')],check=True)
        for month in range(1,4):
            name=f'month{month:02}.bin';p=t/name
            join(sorted(t.glob(f'part*_{month}.bin')),p);require(p,pins[name]);shutil.copy2(p,raw/name)
        for part,pin,names in [('01','d871ab406b22c9f42a4aff7badf3b68ec2ea2a7fbead01db2616e0b8d646013a',('R9_JAN_COINEXX_HYPOTHETICAL_OUTCOME_OVERLAY_V1_20261122.zip','R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip')),('03','61ccdbdab45f1f4532508aa6284840bbba6e58d8fef9e1ab75e989ae2faf14cd',('AOVL30_v11_trajectory_opportunity_research.zip',))]:
            p=t/f'P{part}.zip';join(sorted(ROOT.glob(f'HybridGate_ENTRY_SOURCE_VAULT_P{part}_20261128.zip.part*')),p);require(p,pin)
            with zipfile.ZipFile(p) as z:
                for name in names:
                    target=ROOT/'TL_V16_MASK_REPAIR_WORK/archives'/name if part=='01' else ROOT/name
                    restore_member(z,'archives/'+name,target)
    p=ROOT/'HybridGate_H06R_CYCLE4P_4S_EXACT_TRACE_COMPETING_EXECUTION_20261128.zip';require(p,'b6afbfbe57f193ea341572c6d3d825d1775fe572bd0f32c1cd6792599312abfc')
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            if not n.endswith('/'):restore_member(z,n,W/'original_h06r_cycle4p'/n)
    scratch=ROOT/'tl_gram_scratch';scratch.mkdir(exist_ok=True)
    scanner=scratch/'scan';subprocess.run(['g++','-O3','-std=c++17',str(W/'original_v16/scan.cpp'),'-o',str(scanner)],check=True)
    with np.load(W/'v16_archive_union_all_months.npz') as z:z['f2'].astype('i4').tofile(scratch/'f2.bin')
    subprocess.run([str(scanner),str(raw/'month02.bin'),str(scratch/'f2.bin'),str(scratch/'x2.bin'),str(scratch/'y2.bin'),'-1'],check=True)
    print('Original source and scratch dependencies restored. No training.')
if __name__=='__main__':restore()
