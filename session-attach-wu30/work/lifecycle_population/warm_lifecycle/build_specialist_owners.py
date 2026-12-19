"""Compile isolated copies, leaving original pinned V13 and V18 libraries untouched."""
from pathlib import Path
import subprocess,tempfile
W=Path(__file__).resolve().parent;R=W.parent.parent/'c42/c34/full/triple_ledger_cumulative'
for original,append,out in [('v13_stream_router.cpp','v13_owner_append.cpp','v13_owner_state.so'),('v18_memory.cpp','v18_owner_append.cpp','v18_owner_state.so')]:
    with tempfile.TemporaryDirectory() as d:
        s=Path(d)/original;s.write_text((R/original).read_text()+'\n'+(W/append).read_text())
        subprocess.run(['g++','-O2','-std=c++17','-shared','-fPIC','-I',str(R),'-I',str(W),str(s),'-o',str(W/out)],check=True)
