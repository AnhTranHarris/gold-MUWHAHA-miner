from pathlib import Path
import sysconfig,numpy,subprocess
D=Path(__file__).resolve().parent
subprocess.run(['g++','-O3','-std=c++17','-fPIC','-shared','-fno-fast-math','-ffp-contract=off','-Wall','-Wextra','-I'+sysconfig.get_paths()['include'],'-I'+numpy.get_include(),str(D/'native.cpp'),'-o',str(D/'_native.so')],check=True)
