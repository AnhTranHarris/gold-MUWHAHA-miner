#include "window.hpp"
#include <algorithm>
#include <cassert>
#include <iostream>
#include <vector>
struct Q {int64_t t;};
struct P {int decision,fill;};
int main(){
 using namespace tlhistorical;
 // Includes repeated timestamps, long gap, duplicate fill identity, and
 // prefill advancing to d+1 before the actual frame at d.
 std::vector<Q> q(100000);std::vector<P> probes;
 for(int i=0;i<int(q.size());i++)q[i].t=1700000000000LL+i/2*500+(i>=50000?3600000:0);
 for(int i=0;i+1<int(q.size());i+=30){probes.push_back({i,i+1});if(i%90==0)probes.push_back({i,i+1});}
 Recent recent;uint64_t tests=0,full=0;
 for(int j=1;j<int(q.size());j++){
  for(int d:{j,j-1,j}){
   std::vector<int> a,b;recent.each(q.data(),d,probes,[&](auto&p){a.push_back(p.fill);return true;});
   // Independent oracle uses binary search and deduplicates fill identities.
   auto it=std::lower_bound(probes.begin(),probes.end(),q[d].t-window_ms,[&](const P&p,int64_t t){return q[p.decision].t<t;});
   for(;it!=probes.end()&&it->fill<=d;++it){if(b.empty()||b.back()!=it->fill)b.push_back(it->fill);}
   assert(a==b);++tests;full+=probes.size();
  }
 }
 bool rejected=false;try{recent.each(q.data(),1,probes,[](auto&){return true;});}catch(const std::logic_error&){rejected=true;}assert(rejected);
 std::cout<<"{\"cases\":"<<tests<<",\"window_visits\":"<<recent.visits<<",\"expired_indexes\":"<<recent.expired<<",\"max_visible\":"<<recent.peak<<",\"backsteps\":"<<recent.backsteps<<",\"naive_archive_visits\":"<<full<<"}\n";
}
