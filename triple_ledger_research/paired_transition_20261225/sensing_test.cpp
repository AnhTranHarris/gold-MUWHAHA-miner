#include <cassert>
#include <cstring>
#include <iostream>
#include <fstream>
#include <random>
#include <algorithm>
#include <array>
#include <cstdint>
#include <cmath>
#include <vector>
#include <deque>
struct Q{int64_t t;int32_t b,a;};
#include "sensing.hpp"
#include "topology.hpp"
void check(std::deque<Q>&q,int j){
 std::vector<Q> v(q.begin(),q.end());std::array<float,180> old{},now{};std::array<float,84> left{},right{};
 hg42::feat(v,int(v.size())-1,old.data());hg42::feat_cooperative(q,int(q.size())-1,now.data());
 if(std::memcmp(old.data(),now.data(),sizeof(old))){for(int i=0;i<180;i++)if(std::memcmp(&old[i],&now[i],4)){std::cerr<<"fast "<<j<<" "<<i<<" "<<old[i]<<" "<<now[i]<<"\n";break;}std::abort();}
 hg43::feature(q,int(q.size())-1,left.data());hg43::feature_cooperative(q,int(q.size())-1,right.data());
 if(std::memcmp(left.data(),right.data(),sizeof(left))){for(int i=0;i<84;i++)if(std::memcmp(&left[i],&right[i],4)){std::cerr<<"topology "<<j<<" "<<i<<" "<<left[i]<<" "<<right[i]<<"\n";break;}std::abort();}
}
int main(int argc,char**argv){
 std::mt19937 rng(787171);std::deque<Q> q;int64_t t=0;int b=200000;uint64_t total=0;
 for(int j=0;j<12000;++j){t+=j%1007==0?2010:rng()%300;b+=int(rng()%73)-36;q.push_back({t,b,b+int(rng()%30)});
  while(q.size()>1200||q.size()>13&&q.front().t<t-2000)q.pop_front();check(q,j);++total;}
 q.clear();t=0;
 for(int j=0;j<12000;++j){t+=rng()%7;b+=int(rng()%19)-9;q.push_back({t,b,b+int(rng()%30)});while(q.size()>1200||q.size()>13&&q.front().t<t-2000)q.pop_front();check(q,j);++total;}
 q.clear();
 if(argc==2){std::ifstream f(argv[1],std::ios::binary);assert(f);f.seekg(5015135LL*sizeof(Q));for(int j=0;j<100000;++j){Q z;assert(f.read((char*)&z,sizeof(Q)));q.push_back(z);while(q.size()>1200)q.pop_front();if(j%5==0){check(q,j);++total;}}}
 std::cout<<"PASS: "<<total<<" exact 264-field sensing/topology fixtures, dense bursts, irregular gaps, price/spread ties, Coinexx received quote tape\n";
}
