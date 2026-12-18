from pathlib import Path
import subprocess,sysconfig,numpy
D=Path(__file__).resolve().parent
for src,so in [('packets.cpp','_packets.so'),('transport.cpp','_transport.so')]:
 subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC','-fno-fast-math','-ffp-contract=off','-Wall','-Wextra',
 '-I'+sysconfig.get_paths()['include'],'-I'+numpy.get_include(),str(D/src),'-o',str(D/so)],check=True)
