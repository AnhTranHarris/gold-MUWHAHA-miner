"""Restore exact previously sealed V12 reference caches, with no fitting."""
from pathlib import Path
import argparse,json,subprocess,tempfile,os
from r66_r68_connection import digest
W=Path(__file__).resolve().parent

def restore(months,root=W.parent):
    root=Path(root);source=root/'tl_r66_scratch';derived=root/'tl_v12_complete_work';raw=root/'tl_range05_scratch/raw'
    source.mkdir(parents=True,exist_ok=True);derived.mkdir(parents=True,exist_ok=True)
    receipt=json.loads((W/'v12_chronological_connection_receipt.json').read_text())
    original=json.loads((W/'v12_original_source_windows_receipt.json').read_text())
    if digest(W/'v12_original_source_windows_receipt.json')!=receipt['source_population_receipt_sha256'] or digest(W/'v12_original_sample_identities.npz')!=receipt['sample_identity_sha256']:raise ValueError('V12 sealed reference receipt mismatch')
    def run(*args):subprocess.run([str(x) for x in args],check=True)
    def validate(p,h):
        if digest(p)!=h:raise ValueError(f'V12 sealed source mismatch: {p}')
    out=[]
    with tempfile.TemporaryDirectory(prefix='restore_v12_',dir=source) as td:
        t=Path(td)
        for exe,src in [('native','original_v17/native.cpp'),('scan11','original_v17/src/AOVL30_v11/events.cpp'),('geometry','v12_scan_original.cpp'),('labels','v12_labels_original.cpp'),('dual','v12_signed_reference_labels.cpp')]:
            run('g++','-O3','-std=c++17',W/src,'-o',t/exe)
        for m in months:
            q=raw/f'month{m:02}.bin';pins=original['source_hashes'][str(m)];validate(q,pins[q.name]);n=source/f'n{m}.bin';e=source/f'e{m}.events'
            families=[([(n,pins[n.name])],lambda:run(t/'native',q,t/n.name)),([(source/f'e{m}.{k}',pins[f'e{m}.{k}']) for k in ('events','native','features')],lambda:run(t/'scan11',n,q,t/f'e{m}'))]
            for stem,exe,where,pins0 in [('dc','geometry',derived if m==1 else source,receipt['derived_feature_hashes']),('path','labels',derived,receipt['derived_feature_hashes']),('dual','dual',derived,receipt['source_dual_hashes'])]:
                families.append(([(where/f'{stem}{m}.{k}',pins0[f'{stem}{m}.{k}']) for k in ('native','event')],lambda stem=stem,exe=exe:run(t/exe,n,e,q,t/f'{stem}{m}')))
            for files,generate in families:
                for p,h in files:
                    if p.exists():validate(p,h)
                if not all(p.exists() for p,h in files):
                    generate()
                    for p,h in files:validate(t/p.name,h)
                    for p,h in files:
                        if not p.exists():os.link(t/p.name,p)
            out.append(dict(month=m,verified_files=sum(len(f) for f,_ in families)+1,fit_called=False));print(json.dumps(out[-1]),flush=True)
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('months',type=int,nargs='*');a=p.parse_args();restore(a.months or range(1,10))
