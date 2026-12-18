"""Pin the original H06R4A source and generate exact incremental recurrence."""
from pathlib import Path
import hashlib,subprocess
W=Path(__file__).resolve().parent
R=W.parents[1]/'runtime/triple_ledger_cumulative'
relative='original_h06r_dependencies/HybridGate_H06R_CYCLE4A_APEEG_GRID_DIAGNOSTIC_20261128/grid.cpp'
src=(R/relative).read_bytes()
assert hashlib.sha256(src).hexdigest()=='2ccf7b32a0802210b427ff16c91df9947261787271c1e49ada0d26f26efb5532'
s=src.decode()
rec=s[s.index('int v=mark(j),dv=v-old;'):s.index('bool isref=r[i]>0')]
emit=s[s.index('z[0]=1;'):s.index('if(!labels)continue;')]
assert rec.startswith('int v=mark(j)') and emit.endswith('sqrt(atr[0]*atr[1]));')
template=(W/'incremental_grid.template.cpp').read_text()
assert template.count('@ORIGINAL@')==template.count('@RECURRENCE@')==template.count('@FEATURES@')==1
out=W/'incremental_grid.cpp'
out.write_text(template.replace('@ORIGINAL@',relative).replace('@RECURRENCE@',rec).replace('@FEATURES@',emit))
subprocess.run(['g++','-O3','-std=c++17','-fno-fast-math','-ffp-contract=off','-shared','-fPIC','-I',str(R),str(out),'-o',str(W/'_incremental_grid.so')],check=True)
print('Original recurrence and 40-coordinate extraction copied verbatim, preserving independently reconstructed witness.')
