"""Generate an exact causal forced-event reader, retaining full original scanner for witnesses."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
W=Path(__file__).resolve().parent
R=W.parents[1]/'runtime/triple_ledger_cumulative'
s=(R/'original_h06r_dependencies/HybridGate_H06R_CYCLE4A_APEEG_GRID_DIAGNOSTIC_20261128/grid.cpp').read_text()
header=s[:s.index('struct Bars')].replace('#include <vector>','#include <vector>\n#include <deque>\n#include <array>\n#include <stdexcept>\n#include "specialist_owner_wire.hpp"')
get=s[s.index('double h=-1e20'):s.index('struct Engine')].rstrip()
assert get.endswith('}};')
scan=s[s.index('extern "C" void scan('):].replace('auto q=e.q;','QView q{e.quotes,e.base};')
assert scan.count('QView q')==1
# Earlier events must still advance the exact natural clock and slot count.
# Only feature arithmetic on the earlier rows is omitted: it feeds no
# subsequent feature or state; full scan remains independently available.
anchor='g[ix]=s[i]*3+st;float*z=x+ix*F;'
assert scan.count(anchor)==1
forced=scan.replace('extern "C" void scan(', 'static void forced_scan(').replace(anchor,'g[ix]=s[i]*3+st;if(!isref)continue;float*z=x+ix*F;')
extra=(W/'hazard_grid_state.cpp').read_text().replace('/*INHERITED_BAR_FEATURES*/',get[:-3]).replace('/*INHERITED_GRID_SCAN*/',scan+'\n'+forced)
extra+='''\nextern "C" int wu40_grid_current(void*p,int fill,int8_t side,int frontier,float*x,int32_t*off,int8_t*g){
 try{
  if(!p||!x||!off||!g||fill<0||frontier<=fill||frontier==INT32_MAX||side<0||side>1)return 0;
  auto&e=*static_cast<Engine*>(p);if(!e.raw||frontier>=e.capacity||frontier<e.n-1)return 0;
  if(!e.advance(e.raw+e.n,frontier+1-e.n,frontier+1)||fill<e.base)return 0;
  int32_t ref=frontier-fill,dummy=0;forced_scan(p,&fill,&side,&ref,1,x,off,g,&dummy,&dummy,0);return 1;
 }catch(...){return 0;}
}\n'''
with TemporaryDirectory() as td:
 p=Path(td)/'grid.cpp';p.write_text(header+'\n'+extra)
 subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC','-fno-fast-math','-ffp-contract=off','-I',str(W),str(p),'-o',str(W/'_forced_grid.so')],check=True)
