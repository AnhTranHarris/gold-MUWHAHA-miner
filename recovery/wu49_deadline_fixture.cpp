#include <cstdint>
#include <algorithm>
#include <set>
#include <random>
#include <vector>
#include <cassert>
#include <cstdio>
struct Q{int64_t t;int b,a;};
#include "../work/lifecycle_population/warm_lifecycle/wu49_deadline.hpp"
int main(){
 std::mt19937 rng(49);uint64_t cases=0;
 for(int trial=0;trial<24;trial++){
  std::vector<Q> q(8192);q[0].t=1770000000000LL+trial*10000000;
  for(size_t i=1;i<q.size();i++)q[i].t=q[i-1].t+(rng()%101==0?int(rng()%200000):int(rng()%160));
  std::set<int> p;
  for(int j=1;j<int(q.size());j++){
   if(rng()%5==0)p.insert(j-1);
   while(!p.empty()&&q[j].t-q[*p.begin()].t>150000)p.erase(p.begin());
   for(int lag:{30000,32000,35000,36000,64000,125000})for(int shift:{0,1})for(bool strict:{false,true}){
    bool brute=false;for(int d:p){auto old=q[j-1].t-q[d+shift].t;auto now=q[j].t-q[d+shift].t;
     if(strict?old<=lag&&now>lag:old<lag&&now>=lag){brute=true;break;}}
    assert(tlwake::crossed(p,q.data(),j,lag,shift,strict)==brute);++cases;
   }
  }
 }
 printf("deadline predicates exact over %llu cases (duplicate timestamps, gaps, irregular event populations, strict/inclusive maturity)\n",(unsigned long long)cases);
}
