from pathlib import Path
import subprocess,sysconfig,numpy
D=Path(__file__).resolve().parent
for src,so in [('dispatch.cpp','_dispatch.so'),('deep.cpp','_deep.so')]:
 subprocess.run(['g++','-std=c++17','-O3','-fPIC','-shared','-fno-fast-math','-ffp-contract=off','-Wall','-Wextra',
 '-I'+sysconfig.get_paths()['include'],'-I'+numpy.get_include(),str(D/src),'-o',str(D/so)],check=True)
