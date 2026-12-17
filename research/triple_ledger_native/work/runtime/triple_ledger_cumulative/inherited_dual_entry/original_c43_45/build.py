from pathlib import Path
import shutil,subprocess
P=Path(__file__).resolve().parent;R=P.parent;A=R/'hg_restart42';S=Path('/tmp/hg43/AOVL30_v15/topology.cpp')
for n in ['dual_ledger.hpp','sensing.hpp']:shutil.copyfile(A/n,P/n)
s=S.read_text();f=s[s.index('void feature('):s.index('int main(')];f=f.replace('void feature(const vector<Q>&q','template<class T> void feature(const T&q');(P/'topology.hpp').write_text('#pragma once\nnamespace hg43 { using namespace std;\n'+f+'}\n')
s=(A/'restart_engine.cpp').read_text()
def patch(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
patch('#include "sensing.hpp"','#include "sensing.hpp"\n#include "topology.hpp"\n#include "specialist.hpp"')
patch(' hg41::Ledger dl41;',' hg43::Specialist sp43; std::vector<float> top43;\n hg41::Ledger dl41;')
patch('   if(k==cap31_override_i)chosen=cap31_override_action;','''   if(sp43.advice){auto*top=top43.data()+84LL*k;hg43::feature(sense42.clocks.q,int(sense42.clocks.q.size())-1,top);int s0=cap31_mode?state:sp43.original_state[k];chosen=sp43.decide(k,s0,chosen,j-1,dt,sense42_features.data()+180LL*k,top,dl41);}
   if(k==cap31_override_i)chosen=cap31_override_action;''')
s+='''\nextern "C" int sp43_init(void*p,int m,const float*a,const int8_t*st,const int8_t*g,const int8_t*l){if(!p||m<0||m>8||!a||!st||!g||!l)return 0;auto&r=*static_cast<ReplayState*>(p);if(r.next!=r.start_j||!r.sense42.enabled||r.sp43.advice)return 0;r.sp43.init(r.N/2,m,a,st,g,l);r.top43.assign(84LL*(r.N/2),0);return 1;}
extern "C" int sp43_read(void*p,double*t,float*g,int n){if(!p||!t||!g)return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=r.N/2||!r.sp43.advice)return 0;std::copy(r.sp43.trace.begin(),r.sp43.trace.end(),t);std::copy(r.top43.begin(),r.top43.end(),g);return 1;}
'''
(P/'engine.cpp').write_text(s);subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC','-Wl,-Bsymbolic','-I/tmp/hg31/c13/online',str(P/'engine.cpp'),'-o',str(P/'engine.so')],check=True)
