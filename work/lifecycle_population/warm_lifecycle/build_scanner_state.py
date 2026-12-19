"""Build exact R61 streaming scanner from the inherited source, with bounded
absolute-index quote context and prefix-independent state transfer."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
W=Path(__file__).resolve().parent
R=W.parent.parent.parent/'runtime/triple_ledger_cumulative'
# W is work/lifecycle_population/warm_lifecycle; actual runtime is work/runtime.
R=W.parents[1]/'runtime/triple_ledger_cumulative'
s=(R/'original_h06r_cycle4t/H06R4T/trace.cpp').read_text()
update=s[s.index(' double b=q[i].b,a=q[i].a,sp=a-b,dm=i?'):s.index(' if(f[j]-1!=i)continue;')]
reason=s[s.index('int reason=0;',s.index(' if(f[j]-1!=i)continue;')):s.index(' while(j<N&&f[j]-1==i)')]
assert 'dc[s][c][h].add' in update and 'buy_recovery' in reason
s=s.replace('struct Q{int64_t t;int32_t b,a;};','''struct Q{int64_t t;int32_t b,a;};
struct QView {
 const Q* raw; const deque<Q>* ring; int base;
 const Q& operator[](int i) const {return raw?raw[i]:ring->at(size_t(i-base));}
};''').replace('const vector<Q>&q','const QView&q').replace('vector<Q> q(data,data+n);','QView q{data,nullptr,0};')
assert 'vector<Q>' not in s and s.count('const QView&q')==3
extra=(W/'r61_scanner_state.cpp').read_text().replace('/*INHERITED_UPDATE*/',update).replace('/*INHERITED_REASON*/',reason)
with TemporaryDirectory() as td:
 p=Path(td)/'trace.cpp';p.write_text(s+'\n'+extra)
 subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC','-I',str(W),str(p),'-o',str(W/'r61_scanner_state.so')],check=True)
