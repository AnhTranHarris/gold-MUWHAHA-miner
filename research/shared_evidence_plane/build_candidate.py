"""Build a private candidate from the unchanged protected runtime and assembled parent lineage.
Never overwrite an inherited file. Pass --lineage to the directory where
the parent research modules have been assembled as siblings.
"""
import argparse,subprocess,sys,shutil,tempfile,hashlib,json
from pathlib import Path
D=Path(__file__).resolve().parent
def run(*args):
    subprocess.run([str(a) for a in args],check=True)
def copy(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.is_symlink():dst.unlink()
    shutil.copy2(src,dst)
def overlay(src,dst):
    for f in src.rglob('*'):
        if f.is_file():copy(f,dst/f.relative_to(src))
def main():
    p=argparse.ArgumentParser();p.add_argument('runtime',type=Path);p.add_argument('stage',type=Path)
    p.add_argument('--lineage',type=Path,default=D.parent);a=p.parse_args()
    root=a.runtime.resolve();stage=a.stage.resolve();lineage=a.lineage.resolve()
    if stage.exists() or stage==root or root in stage.parents:raise ValueError('stage must be a fresh directory outside the protected runtime')
    stage.mkdir(parents=True)
    run('cp','-as',str(root)+'/.' ,str(stage))
    with tempfile.TemporaryDirectory(prefix='tl_evidence_') as td:
        t=Path(td);gen=t/'lineage'
        # Copy small generator sources to prevent writes to the inherited repo.
        for name in ('rolling_ledger_plane','single_execution_owner','event_policy_plane','resident_inference','shared_source_plane'):
            src=lineage/name
            if not src.is_dir():raise FileNotFoundError(f'assemble parent module: {src}')
            for f in src.iterdir():
                if f.is_file() and f.suffix in ('.py','.hpp'):copy(f,gen/name/f.name)
        run(sys.executable,gen/'single_execution_owner/install_owner.py',root,t/'owner')
        overlay(t/'owner',stage)
        run(sys.executable,gen/'event_policy_plane/generate.py',stage,t/'generated')
        # Retain original V12 in private staging solely for component QC.
        copy(t/'generated/v12_received.hpp',stage/'reference_v12.hpp')
        s18=(t/'generated/v18_received.hpp').read_text();a18=s18.index('inline void feature');b18=s18.index('class Connection');(stage/'reference_v18.hpp').write_text('#pragma once\nnamespace hgaovl18_ref {using namespace std; constexpr int TARGETS=24;\n'+s18[a18:b18]+'}\n')
        overlay(t/'generated',stage)
        expected=json.loads((D/'input_sha256.json').read_text())
        for rel,digest in expected.items():
            f=(t/'generated'/rel)
            if hashlib.sha256(f.read_bytes()).hexdigest()!=digest:raise RuntimeError(f'pinned generated source mismatch: {rel}')
        run(sys.executable,D/'install.py',t/'generated',t/'candidate')
        overlay(t/'candidate',stage)
        copy(gen/'event_policy_plane/source_policy.hpp',stage/'source_policy.hpp')
        copy(gen/'shared_source_plane/source_quote_view.hpp',stage/'source_quote_view.hpp')
        run(sys.executable,gen/'event_policy_plane/build_views.py',stage,t/'views')
        # Same prior O2 catalog build, same six already-incremental scanners.
        s=(stage/'build_triple_native_catalog.sh').read_text()
        for old,new in [('clang++ -O0 -std=c++17','g++ -O2 -ffp-contract=off -std=c++17'),('engine_aovl_triple_native_catalog.so','engine_aovl_evidence_owner.so')]:
            if old not in s:raise RuntimeError(f'protected build mismatch: {old}')
            s=s.replace(old,new)
        names=('v6_geometry','v7_geometry','v8_scan','v9_scan','v10_scan','v11_scan')
        line="\n".join(f"s=s.replace('-l:{n}.so','-l:{n}_view.so')" for n in names)
        needle="subprocess.run(['bash'"
        if s.count(needle)!=1:raise RuntimeError('protected build driver mismatch')
        s=s.replace(needle,line+"\n"+needle)
        script=stage/'.build_shared_evidence.sh';script.write_text(s);run('bash',script)
        run('g++','-O3','-std=c++17','-ffp-contract=off','-fno-fast-math','-fPIC','-shared',D/'density.cpp','-o',stage/'density.so')
        print('Candidate binary:',stage/'engine_aovl_evidence_owner.so')
if __name__=='__main__':main()
