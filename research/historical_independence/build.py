"""Build from a VERIFIED parent private stage, never alter inherited data."""
from pathlib import Path
import subprocess,sys,shutil
D=Path(__file__).resolve().parent
parent,stage,lineage=map(lambda x:Path(x).resolve(),sys.argv[1:])
if stage.exists() or stage==parent or parent in stage.parents:raise ValueError('fresh stage required')
stage.mkdir(parents=True)
subprocess.run(['cp','-as',str(parent)+'/.' ,str(stage)],check=True)
for name in ('aovl_native.hpp','window.hpp','catalog.hpp'):
    p=stage/name
    if p.is_symlink():p.unlink()
subprocess.run([sys.executable,D/'install.py',parent,stage],check=True)
subprocess.run([sys.executable,D/'bootstrap.py',stage],check=True)
script=(parent/'.build_shared_evidence.sh').read_text()
assert script.count('engine_aovl_evidence_owner.so')==1
p=stage/'.build_historical.sh';p.write_text(script.replace('engine_aovl_evidence_owner.so','engine_aovl_historical_independence.so'))
subprocess.run(['bash',p],check=True)
source=stage/'finite_routes.cpp'
subprocess.run([sys.executable,D/'generate_routes.py',lineage,source],check=True)
subprocess.run(['g++','-O3','-std=c++17','-ffp-contract=off','-fPIC','-shared',source,'-o',stage/'finite_routes.so'],check=True)
