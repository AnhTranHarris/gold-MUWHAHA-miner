"""Generate causal bounded observed-grid owner with original scan and bar arithmetic."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
W=Path(__file__).resolve().parent
R=W.parents[1]/'runtime/triple_ledger_cumulative'
s=(R/'original_h06r_dependencies/HybridGate_H06R_CYCLE4A_APEEG_GRID_DIAGNOSTIC_20261128/grid.cpp').read_text()
header=s[:s.index('struct Bars')].replace('#include <vector>','#include <vector>\n#include <deque>\n#include <array>\n#include <stdexcept>\n#include "specialist_owner_wire.hpp"')
get=s[s.index('double h=-1e20'):s.index('struct Engine')].rstrip()
assert get.endswith('}};')
get=get[:-3]  # close original method and class
scan=s[s.index('extern "C" void scan('):].replace('auto q=e.q;','QView q{e.quotes,e.base};')
assert scan.count('QView q')==1
extra=(W/'hazard_grid_state.cpp').read_text().replace('/*INHERITED_BAR_FEATURES*/',get).replace('/*INHERITED_GRID_SCAN*/',scan)
with TemporaryDirectory() as td:
 p=Path(td)/'grid.cpp';p.write_text(header+'\n'+extra)
 subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC','-I',str(W),str(p),'-o',str(W/'hazard_grid_state.so')],check=True)
