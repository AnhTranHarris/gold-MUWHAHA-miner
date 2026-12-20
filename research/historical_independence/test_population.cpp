#include "window.hpp"
#include <vector>
#include <fstream>
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <chrono>
#include <cmath>
struct Q {int64_t t;int32_t b,a;};static_assert(sizeof(Q)==16);
struct P {int decision,fill;};
int main(int argc,char**argv){
 assert(argc==2);unsigned long long total=0,checks=0,visits=0,backsteps=0,naive=0,peak=0,events=0;
 for(int m=1;m<=9;m++){
  char name[40];snprintf(name,sizeof(name),"/month%02d.bin",m);std::ifstream f(std::string(argv[1])+name,std::ios::binary);assert(f);
  std::vector<Q> q(90000);f.seekg(5015135LL*16);f.read(reinterpret_cast<char*>(q.data()),q.size()*16);assert(f.gcount()==int64_t(q.size()*16));assert(std::is_sorted(q.begin(),q.end(),[](const Q&a,const Q&b){return a.t<b.t;}));
  std::vector<P> p;int64_t bucket=-1,last=INT64_MIN/2;int mid=0;
  for(int j=0;j+1<int(q.size());j++){int64_t k=q[j].t/30000;int w=q[j].b+q[j].a;if(k!=bucket){p.push_back({j,j+1});bucket=k;}if(q[j].t-last>=15000&&(last<0||std::abs(w-mid)>=200)){p.push_back({j,j+1});last=q[j].t;mid=w;}}
  tlhistorical::Recent window;uint64_t observed=0;
  // Every real quote is checked at both the source receive frontier and
  // preceding decision frontier. No admission or settlement simulated.
  for(int j=1;j<int(q.size());j++)for(int d:{j,j-1}){
   std::vector<int>a,b;window.each(q.data(),d,p,[&](auto&x){a.push_back(x.fill);return true;});
   auto first=std::lower_bound(p.begin(),p.end(),q[d].t-tlhistorical::window_ms,[&](const P&x,int64_t t){return q[x.decision].t<t;});
   for(;first!=p.end()&&first->fill<=d;first++)if(b.empty()||b.back()!=first->fill)b.push_back(first->fill);
   assert(a==b);observed+=std::upper_bound(p.begin(),p.end(),d,[](int v,const P&x){return v<x.fill;})-p.begin();++checks;
  }
  total+=q.size();visits+=window.visits;backsteps+=window.backsteps;peak=std::max<unsigned long long>(peak,window.peak);naive+=observed;events+=p.size();
  fprintf(stderr,"month %02d quotes=%zu probes=%zu max=%llu\n",m,q.size(),p.size(),(unsigned long long)window.peak);
 }
 printf("{\"quotes\":%llu,\"chronological_view_checks\":%llu,\"visible_probe_visits\":%llu,\"prior_quote_views\":%llu,\"full_prefix_rows_comparison\":%llu,\"peak_visible_unique_probes\":%llu,\"clock_probe_rows\":%llu}\n",total,checks,visits,backsteps,naive,peak,events);
}
