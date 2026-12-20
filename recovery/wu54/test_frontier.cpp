#include <algorithm>
#include <array>
#include <cstdint>
#include <climits>
#include <vector>
#include <tuple>
#include <stdexcept>
#include <random>
#include <iostream>
#include <cassert>
struct Q{int64_t t;int32_t b,a;};
#include "lifecycle_frontier.hpp"
struct Clock{int lastj,lastband,laststate,count;};
bool original(std::vector<Clock>&b,const Q*q,int j,int64_t age,int band,int st,int count,bool ex){
 bool ev=false;
 for(auto&c:b)if(c.count<64&&age>=250&&((q[j].t-q[c.lastj].t>=1500)||(q[j].t-q[c.lastj].t>=500&&(band!=c.lastband||st!=c.laststate)))){ev=true;c.lastj=j;c.lastband=band;c.laststate=st;++c.count;}
 if(count<64&&ex)b.push_back({j,band,st,count+1});
 std::sort(b.begin(),b.end(),[](auto&a,auto&b){return std::tie(a.lastj,a.lastband,a.laststate,a.count)<std::tie(b.lastj,b.lastband,b.laststate,b.count);});
 b.erase(std::unique(b.begin(),b.end(),[](auto&a,auto&b){return std::tie(a.lastj,a.lastband,a.laststate,a.count)==std::tie(b.lastj,b.lastband,b.laststate,b.count);}),b.end());return ev;
}
int main(){
 std::mt19937 gen(54);uint64_t old=0,newn=0;
 for(int trial=0;trial<100;trial++){
  std::vector<Q> q(1000);q[0]={1795536000000LL,450000,450020};
  std::vector<Clock>a,b;
  int nat=0;
  for(int j=1;j<int(q.size());j++){
   q[j]={q[j-1].t+int(gen()%200),q[j-1].b+int(gen()%21)-10,q[j-1].a+int(gen()%21)-10};
   auto age=q[j].t-q[0].t;int band=int(gen()%15)-7,st=gen()%3;bool ex=gen()%3==0;
   bool x=original(a,q.data(),j,age,band,st,nat,ex);
   bool y=tl54::branches(b,q.data(),j,age,band,st,nat,ex);
   assert(x==y);if(gen()%10==0&&nat<64)++nat;old+=a.size();newn+=b.size();
  }
 }
 tl54::Range r;std::vector<Q>q(10000);int checks=0;
 for(int j=0;j<int(q.size());j++){
   int b=450000+int(gen()%5000);q[j]={1795536000000LL+j,b,b+int(gen()%50)};r.add(q.data(),j);
   if(j%3==0){int l=gen()%(j+1);auto got=r.query(q.data(),l,j);tl54::Ext x;for(int i=l;i<=j;i++)x=tl54::merge(x,tl54::point(q[i]));
     assert(std::tie(x.bl,x.bh,x.al,x.ah)==std::tie(got.bl,got.bh,got.al,got.ah));++checks;}
 }
 std::cout<<"100000 clock quote transitions exact; branch states "<<old<<" -> "<<newn<<"; "<<checks<<" causal range checks exact, "<<r.indexed<<" indexed, "<<r.fallback<<" fallback\n";
}
