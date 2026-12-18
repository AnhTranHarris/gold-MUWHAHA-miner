from pathlib import Path
import subprocess,sysconfig,numpy
D=Path(__file__).resolve().parent
subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC','-fno-fast-math','-ffp-contract=off','-Wall','-Wextra','-I'+sysconfig.get_paths()['include'],'-I'+numpy.get_include(),str(D/'source_packets.cpp'),'-o',str(D/'_source_packets.so')],check=True)
