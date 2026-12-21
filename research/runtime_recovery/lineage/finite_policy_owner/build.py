"""Reproduce this checkpoint's two source owners in a fresh external stage."""
from pathlib import Path
import argparse,subprocess,sys
d=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('stage',type=Path)
p.add_argument('--runtime',required=True,type=Path)
a=p.parse_args()
subprocess.run([sys.executable,str(d.parent/'chronological_delivery/build.py'),str(a.stage),'--runtime',str(a.runtime)],check=True)
subprocess.run(['g++','-O3','-std=c++17','-ffp-contract=off','-fPIC','-shared',str(d/'routes.cpp'),'-o',str(a.stage/'finite_routes.so')],check=True)
print('Source owner:',a.stage/'engine_aovl_native_retention.so','policy owner:',a.stage/'finite_routes.so')
