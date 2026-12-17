"""Compile the exact additive observer loop in an isolated source-schedule
harness. This tests clock/contract arithmetic, not protected account replay.
"""
from pathlib import Path
import subprocess,tempfile
W=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as t:
 p=Path(t)/'native.cpp';p.write_text((W/'engine_aovl.cpp').read_text())
 for k,n in [('r','event'),('t','fill'),('u','contract'),('w','memory'),('n','hypothesis'),('b','hazard'),('d','surface')]:subprocess.run(['python',str(W/f'add_h06r4{k}_{n}_engine.py'),str(p)],check=True,cwd=W)
 s=p.read_text();types=s[s.index('using H06R4BObserve='):s.index('using H06R4NObserve =')];block=s[s.index('  // Natural adaptive grid and original 4B six-contract resolver.'):s.index('  // Deliver only evidence strictly earlier than the current quote.')]
 cpp='''#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include <stdexcept>
#include <array>
#include <cstring>
struct Q{int64_t t;int32_t b,a;};struct Position{int i,phase;struct {int ord;} order;};
'''+types+'''
struct Probe{H06R4BObserve h06r4b_observe=nullptr;H06R4BResolved h06r4b_resolved=nullptr;std::vector<H06R4BActive> h06r4b_active;int64_t h06r4b_events=0,h06r4b_resolutions=0; bool h06r4d_enabled=false;std::vector<H06R4DRow> h06r4d_rows;
void run(const Q*q,int n,const int*f,const int8_t*s,const int*r,int N){std::vector<Position>open;std::vector<std::array<int64_t,3>>rows(N);int cursor=0;auto row=[&](int id){return rows.at(id).data();};
for(int j=0;j<n;j++){auto now=q[j].t;bool gap=j>0&&now-q[j-1].t>2000;while(cursor<N&&f[cursor]==j){int id=cursor++;int v=q[j].b-q[j].a-2;open.push_back({id,0,{-1}});for(int side=0;side<2;side++)h06r4b_active.push_back({id,j,s[id],side,v,v,j});}
for(auto&p:open)if(r[p.i]>0&&f[p.i]+r[p.i]==j){p.phase=3;p.order.ord=j;row(p.i)[2]=j;}
'''+block+'''
}}};
extern "C" void* create_probe(){return new Probe();}
extern "C" void free_probe(void*p){delete (Probe*)p;}
extern "C" int hg_h06r4b_bind(void*p,H06R4BObserve a,H06R4BResolved b){if(!p||!a||!b)return 0;auto&z=*(Probe*)p;z.h06r4b_observe=a;z.h06r4b_resolved=b;return 1;}
extern "C" int64_t hg_h06r4b_count(void*p,int kind){auto&z=*(Probe*)p;return kind==0?z.h06r4b_events:z.h06r4b_resolutions;}
extern "C" int hg_h06r4d_enable(void*p){((Probe*)p)->h06r4d_enabled=true;return 1;}
extern "C" int64_t hg_h06r4d_count(void*p){return ((Probe*)p)->h06r4d_rows.size();}
extern "C" int hg_h06r4d_copy(void*p,int32_t*out,int64_t n){auto&a=*(Probe*)p;if(n!=int64_t(a.h06r4d_rows.size()))return 0;std::memcpy(out,a.h06r4d_rows.data(),n*sizeof(H06R4DRow));return 1;}
extern "C" int run_probe(void*p,const Q*q,int n,const int*f,const int8_t*s,const int*r,int N){try{((Probe*)p)->run(q,n,f,s,r,N);return 1;}catch(...){return 0;}}
''';p.write_text(cpp);subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',str(p),'-o',str(W/'h06r4d_observer_probe.so')],check=True)
