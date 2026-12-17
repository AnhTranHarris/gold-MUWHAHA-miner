"""Compile complementary destructive-path labels from original 4E geometry.
Only the sign of the two settled cash outcomes is reversed. Source archive is untouched.
"""
from pathlib import Path
import subprocess,tempfile
W=Path(__file__).resolve().parent;s=(W/'original_h06r_cycle4e/atlas.cpp').read_text()
old='int now=cash(q,u,e0,s),later=cash(q,u,e1,s),d=later-now;';assert s.count(old)==1
s=s.replace('extern "C" void atlas(', 'extern "C" void atlas_loss(').replace(old,'int now=-cash(q,u,e0,s),later=-cash(q,u,e1,s),d=later-now;')
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'atlas.cpp';p.write_text(s);subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',str(p),'-o',str(W/'h06r4e_loss_objective.so')],check=True)
